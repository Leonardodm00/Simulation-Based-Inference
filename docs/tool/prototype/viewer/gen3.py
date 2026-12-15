#!/usr/bin/env python3
"""The guided screen as an interactive prototype (minimal look, D-186..D-188):
the probe with a statistic per electrode, the raster with zoom, a span chosen
by dragging, playback of the activity on the probe, an animated menu and a
live palette switch. Every name and number is a placeholder; the spikes are
drawn here from a seed."""
import io
import re
import json
import os
import random
import sys

import gen2 as G

ROOT = G.ROOT
T_REC, N_EL, NCOL = 60.0, 64, 8
CENTRES = [(1, 1), (5, 2), (2, 5), (6, 6)]

# ------------------------------------------------------------------ tutorials (wave 2)
# D-232: the shared sources are read from this repository (frames/, builder/), never from a session's copy; the
# frame's tours and its written page are this folder's own files (main.tours.json, main.md), which replace
# frames/tours/main.tours.json and main.md when the branch is merged
HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = os.path.normpath(os.path.join(HERE, "..", "frames"))
BUILDER = os.path.normpath(os.path.join(HERE, "..", "builder"))
TOOL = "/home/claude/tool"
TOURS_PATH = os.path.join(HERE, "main.tours.json")
PAGE_PATH = os.path.join(HERE, "main.md")


def _read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


NAMES = json.loads(_read(os.path.join(PROTO, "shared", "names.json")))

# Display names of the synthetic project's ten parameters: the code's axes of
# hpc/joint/stage1/bench_burst_provider.py:BENCH_AXES, in its order, written out in words.
AXIS_WORDS = {"burst_rate": "Burst rate", "irregularity": "Irregularity", "ibi_cv": "CV of the inter-burst intervals",
              "n_fragments": "Fragments per burst", "intraburst_rate": "Intra-burst rate", "participation_mean": "Mean participation",
              "burst_duration": "Burst duration", "fragment_duty": "Fragment duty", "participation_kappa": "Participation concentration",
              "background": "Background rate"}
UNIT_WORDS = {"bursts/s": "bursts/s", "dimensionless": "", "count": "", "spikes/s": "spikes/s", "probability": "probability",
              "s": "s", "spikes/s/neuron": "spikes/s per neuron"}


def synth_source():
    """The values of the 'Synthetic tutorial data' source, every one read from the synthetic project's files:
    hpc/pipeline/projects/synth/synth.json (synthetic.builder, .sim, .real, .searches; search.shape_anchors,
    the budget; best_fit.member_seeds), synth_rec_eval.json (n_post, seed, batch_rows, gate.alpha: the
    recorded path the tool uses), hpc/joint/stage1/bench_burst_provider.py (BENCH_AXES: names, ranges and
    units of the ten axes; load_bench_provider's gaussian_window, the IFR smoothing sd every bank was built
    with: build_latent_bank.py calls load_bench_provider without that argument). Nothing here is invented:
    the posterior values the screens show stay illustrative and are labelled so."""
    import re
    proj = os.path.join(TOOL, "hpc", "pipeline", "projects", "synth")
    cfg = json.loads(_read(os.path.join(proj, "synth.json")))
    rec = json.loads(_read(os.path.join(proj, "synth_rec_eval.json")))
    prov = _read(os.path.join(TOOL, "hpc", "joint", "stage1", "bench_burst_provider.py"))
    block = prov[prov.index("BENCH_AXES = ("):prov.index("BENCH_LABEL_IDX = (")]
    axes = re.findall(r'\("(\w+)",\s*([\d.]+),\s*([\d.]+)\),\s*#\s*(\S+)', block)
    gw = float(re.search(r"def load_bench_provider\([^)]*gaussian_window=([\d.]+)", prov).group(1))
    syn, b = cfg["synthetic"], cfg["synthetic"]["builder"]
    fs, T = float(b["fs"]), float(b["T_win"])
    wpd = int(b["wells_per_donor"])
    cohorts = []
    for r in syn["real"]:
        donors = int(b["n_classes"]) * int(r["donors_per_class"])
        cohorts.append({"name": r["name"], "pi": r["pi"], "donors": donors, "wells": donors * wpd, "per_well": int(r["n_windows"]),
                        "windows": donors * wpd * int(r["n_windows"]), "gap": "no gap" if not r["pi"] else "gap " + ("%g" % r["pi"])})
    camp = NAMES["campaigns"]
    # the arm is kept as its key (A1, A2, A5): the frame shows it through the names table, arm(k)
    searches = [{"arm": camp[q["campaign"]]["arm"], "cohort": q["real"]} for q in syn["searches"]]
    model = [q for q in searches if q["arm"] == "A2"][0]
    s = cfg["search"]
    out = {
        "label": NAMES["presets"]["synth"],
        "params": [[AXIS_WORDS[n], UNIT_WORDS[u], float(lo), float(hi)] for (n, lo, hi, u) in axes],
        "p": int(s["shape_anchors"]["d_theta"]), "n_label": len(b["label_axes"]), "n_free": len(axes) - len(b["label_axes"]),
        "fs": fs, "T_win": T, "W": int(round(fs * T)), "bin_ms": int(round(1000.0 / fs)), "smooth_ms": int(round(1000 * gw)),
        "neurons": int(b["n_neurons"]), "conditions": int(b["n_classes"]), "wells_per_donor": wpd,
        "sim_theta": int(syn["sim"]["n_theta"]), "sim_windows": int(syn["sim"]["n_theta"]) * wpd * int(syn["sim"]["n_windows"]),
        "cohorts": cohorts, "searches": searches, "model": model,
        "trials": int(s["n_initial_points"]) + int(s["gp_rounds"]) * int(s["trials_per_round"]),
        "n_initial": int(s["n_initial_points"]), "gp_rounds": int(s["gp_rounds"]), "per_round": int(s["trials_per_round"]),
        # the search's space as the synthetic project sets it (search.shape_anchors, .space_overrides, .flow): the architecture
        # window shows its ranges through the model builder's own space.js (D-232, V3.4)
        "space": {"shape": s["shape_anchors"], "ov": s["space_overrides"], "flow": s["flow"]},
        "campaigns": sorted(set(q["campaign"] for q in syn["searches"]), key=lambda c: list(camp).index(c)),
        # the GP's other keys (config.py SCHEMA: search.gp_seed, .train_seed, .gp_noise_sigma) for the architecture window
        # (D-236, V6.5); the illustrative example takes the repository's project 1 (giulia.json) for them
        "gpx": {k: s[k] for k in ("gp_seed", "train_seed", "gp_noise_sigma")},
        "demo_gpx": {k: json.loads(_read(os.path.join(TOOL, "hpc", "pipeline", "projects", "giulia", "giulia.json")))["search"][k]
                     for k in ("gp_seed", "train_seed", "gp_noise_sigma")},
        "members": len(cfg["best_fit"]["member_seeds"]), "n_post": int(rec["n_post"]), "seed": int(rec["seed"]),
        "batch_rows": int(rec["batch_rows"]), "alpha": float(rec["gate"]["alpha"]),
        # the banks' folders: stages/synthetic.py bank_dir (<banks_root>/<dataset>_sim, <dataset>_real_<name>), the shards
        # shard_%04d.npz with their .json (SynthBankStage), BANK_RECORD.json (RECORD_FILE); n_theta x wells / traces_per_shard
        "dataset": cfg["dataset"], "shards": int(syn["sim"]["n_theta"]) * wpd // int(syn["sim"]["traces_per_shard"]),
        "bank_ncpus": int(syn["bank_job"]["ncpus"]),
        # where it runs: synth.json's own values (envs, driver, search.trial, the search's limits, best_fit, resources)
        "cluster": {"envs": cfg["envs"], "driver": cfg["driver"], "trial": s["trial"], "max_concurrent_trials": int(s["max_concurrent_trials"]),
                    "max_total_walltime_h": s["max_total_walltime_h"], "best_fit": cfg["best_fit"], "max_cores": int(cfg["resources"]["max_cores"])},
    }
    assert out["p"] == len(out["params"]) == 10, "the synthetic project's theta width and BENCH_AXES disagree"
    return out


SYNTH = synth_source()

# the explanations' texts (D-202): the optional first argument, else texts/explain.json; an id it lacks comes from the stub
TEXTS_PATH = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".json") else os.path.join(PROTO, "texts", "explain.json")
STUB_PATH = os.path.join(PROTO, "shared", "explain_stub.json")
EXIDS = json.loads(_read(os.path.join(PROTO, "shared", "explain_ids.json")))


def explain_db():
    stub = json.loads(_read(STUB_PATH))
    db = json.loads(_read(TEXTS_PATH)) if os.path.exists(TEXTS_PATH) else {"params": {}}
    params = dict(db.get("params", {}))
    for g in EXIDS["groups"]:
        for i in EXIDS["groups"][g]:
            if i not in params:
                params[i] = stub["params"][i]
    out = {"params": params, "names": db.get("names") or dict(NAMES["arms"])}
    text = json.dumps(out, ensure_ascii=False)
    assert "{{" not in text and "</" not in text and "\u2028" not in text, "a text cannot be inlined"
    return out


def _slice(text, start):
    """A shared runtime without its header comment and its node export."""
    return text[text.index(start):text.index("if (typeof module")].rstrip()


def make_spikes(seed=5):
    """64 sorted lists of spike times in centiseconds over 60 s; 9 silent
    electrodes; network bursts shared by most electrodes, a background rate
    of each electrode's own. Returns (spikes, member) with member[e] the
    subregion's index or -1."""
    rng = random.Random(seed)
    member = [-1] * N_EL
    for j, (cx, cy) in enumerate(CENTRES):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                member[(cy + dy) * NCOL + (cx + dx)] = j
    free = [e for e in range(N_EL) if member[e] < 0]
    silent = set(rng.sample(free, 9))
    bursts = sorted(rng.uniform(2, 58) for _ in range(11))
    spikes = []
    for e in range(N_EL):
        if e in silent:
            spikes.append([])
            continue
        col, row = e % NCOL, e // NCOL
        gain = 0.35 + 0.65 * (0.5 + 0.5 * (1 - abs(col - 3.5) / 3.5)) * rng.uniform(0.5, 1.2)
        ts = []
        tcur = rng.expovariate(1.0)
        bg = rng.uniform(0.15, 1.6) * gain
        while tcur < T_REC:
            ts.append(tcur)
            tcur += rng.expovariate(bg)
        for b in bursts:
            if rng.random() < 0.55 + 0.4 * gain:
                lag = 0.02 * (col + row) + rng.uniform(0, 0.05)
                for _ in range(rng.randint(2, int(3 + 9 * gain))):
                    ts.append(b + lag + abs(rng.gauss(0, 0.09)))
        cs = sorted(set(int(round(100 * x)) for x in ts if 0 <= x < T_REC))
        spikes.append(cs)
    return spikes, member


def raster_paths(spikes, member):
    """Two path strings in a viewBox 6000 x 320 (100 units per second, 5 per
    electrode): the electrodes outside every subregion, and those inside."""
    out = {False: [], True: []}
    for e, cs in enumerate(spikes):
        y = e * 5 + 0.8
        out[member[e] >= 0].append("".join("M%d %.1fv3.4" % (c, y) for c in cs))
    return "".join(out[False]), "".join(out[True])


def _c(cx, cy, r):
    return "M%g %ga%g %g 0 1 0 %g 0a%g %g 0 1 0 %g 0" % (cx - r, cy, r, r, 2 * r, r, r, -2 * r)


# the tool's own line icons, 20 x 20, one stroke weight, round ends (D-194)
ICONS = {
    "data": "M2.5 10h3l1.5-5.5 2.5 11 2-8 1.5 2.5h4.5",
    "regions": "M4 4h5v5H4zM11 4h5v5h-5zM4 11h5v5H4z" + _c(13.5, 13.5, 2.5),
    "prep": "M4 16v-4M7.5 16V8M11 16v-6M14.5 16V5M3 4c4 0 5 3 7 3s3-3 7-3",
    "sim": _c(10, 4.5, 2) + _c(4.5, 14.5, 2) + _c(15.5, 14.5, 2) + "M9 6.3l-3.5 6.4M11 6.3l3.5 6.4M6.5 14.5h7",
    "search": _c(10, 10, 6.5) + _c(10, 10, 2.5) + "M10 2v2.5M10 15.5V18M2 10h2.5M15.5 10H18",
    "train": "M4 3.5v12.5h12.5M6 5.5c1.5 6 4.5 8.5 9.5 8.5",
    "model": "M4 3.5v12.5h12.5M5.5 14.5l9-9M5.5 14.5c4-1 6.5-4 9-9",
    "infer": "M2.5 10h6M6 7.5L8.5 10 6 12.500M10 15.5c2.200 0 2.200-10 4-10s1.800 10 4 10",
    "post": "M2.500 15.5h15M3.500 15.5c3 0 3.500-10.500 6.500-10.500s3.500 10.500 6.500 10.500M10 5v10.500",
    "summary": "M4.500 3.500h11v13h-11zM7 7.500h6M7 10.500h6M7 13.500h3.500",
    "load": "M10 3v9M6.500 8.500L10 12l3.500-3.500M4 16h12",
    "run": "M6 4l10 6-10 6z",
    "arch": "M3 7.500h3.500v5H3zM8.250 4.500h3.500v11h-3.500zM13.500 8.500H17v3h-3.500zM6.500 10h1.750M11.750 10h1.750",
    "settings": "M3.500 6h6M14 6h2.500M3.500 14h2.500M10.500 14h6" + _c(11.75, 6, 2.25) + _c(8.25, 14, 2.25),
    # the settings menu's gear (D-232, V1): a ring with eight teeth
    "gear": _c(10, 10, 2.6) + "".join("M%.2f %.2fL%.2f %.2f" % (10 + 4.6 * c, 10 + 4.6 * sn, 10 + 7.2 * c, 10 + 7.2 * sn)
                                       for c, sn in [(1, 0), (0.7071, 0.7071), (0, 1), (-0.7071, 0.7071), (-1, 0), (-0.7071, -0.7071), (0, -1), (0.7071, -0.7071)])
            + _c(10, 10, 5.2),
    # the workflows' menu (D-236, V6.1): a flow that branches
    # the Results step and its three substeps (D-238, V9.2): a fan of three; a pulse over a scale (the networks' diagnostics);
    # a density over its axis (the posteriors); points gathered in two clouds (the embeddings)
    "results": "M10 16V9M10 9L4.500 4.500M10 9l5.500-4.500M10 9V3" + _c(4.5, 4.5, 1.4) + _c(15.5, 4.5, 1.4) + _c(10, 3, 1.4),
    "rdiag": "M3 16.500h14M3 11.500h2.500l1.500-4 2.500 8 2-6 1.500 2H17",
    "rpost": "M2.500 16h15M3.500 16c3 0 4-10 6.500-10S13 16 16.500 16M10 6v10",
    "remb": _c(5.5, 6.5, 1.1) + _c(7.5, 9, 1.1) + _c(4.5, 10, 1.1) + _c(13.5, 12.5, 1.1) + _c(15.5, 10, 1.1) + _c(12.5, 15, 1.1) + _c(15, 15, 1.1),
    "branch": _c(4, 10, 1.8) + _c(16, 5, 1.8) + _c(16, 15, 1.8) + "M5.8 10h2.700c1.500 0 2-5 3.500-5h2.200M8.500 10c1.500 0 2 5 3.500 5h2.200",
    # the Processing step (D-232): a trace over bars
    "proc": "M2.500 8h3l1.500-4.500 2.500 9 2-6.500 1.500 2h4.500M4 17v-2.500M8 17v-4M12 17v-3M16 17v-5",
    "layout": "M3.500 3.500h13v13h-13zM3.500 8.500h13M9 8.500v8",
    "style": _c(10, 10, 6.5) + "M10 3.500v13M10 7l4.500-2M10 10.500h6.500M10 14l4.500 1.500",
    "workflow": _c(4, 10, 1.75) + _c(10, 10, 1.75) + _c(16, 10, 1.75) + "M5.750 10h2.500M11.750 10h2.500",
    "layer": "M10 3.500l7 3.500-7 3.500-7-3.500zM3.500 10.500l6.500 3.250 6.500-3.250M3.500 13.750L10 17l6.500-3.250",
    "close": "M5 5l10 10M15 5L5 15",
    "remove": "M5.500 10h9",
    "up": "M10 15V5M6 9l4-4 4 4",
    "down": "M10 5v10M6 11l4 4 4-4",
    "add": "M10 4.500v11M4.500 10h11",
    "rename": "M4 16l1-4 8-8 3 3-8 8zM11.500 5.500l3 3",
    # D-242 (V16.5a): the project control -- a folder with a band across it (a project is a name and a folder)
    "project": "M2.500 16V5h5.500l1.500 2h8v9zM2.500 10h15",
    "folder": "M2.500 15.500V5h5.500l1.500 2h8v8.500z",
}

# D-242 (V16.1): every substep of every step has an icon of its own, in the family of the results' three (20 x 20, one
# stroke, round ends): the table {step, substep, icon}. No two substeps of one step share an icon; none is used in the page
# with another meaning. What each depicts is in SUBICON_WHAT (the report's table is printed from it).
ICONS.update({
    "srec": "M4 4h12v12H4z" + _c(7.5, 7.5, 1) + _c(12.5, 7.5, 1) + _c(7.5, 12.5, 1) + _c(12.5, 12.5, 1),
    "sdet": "M2.500 8h15M2.500 13h4.500l2-9 2 11 1.500-2h5" + _c(9, 4, 1.2),
    "sprep": "M3 4h14l-5.500 6.500V16l-3-1.500v-4z",
    "sfold": "M2.500 15.500V5h5.500l1.500 2h8v8.500z",
    "slist": _c(4.5, 6, 0.9) + _c(4.5, 10, 0.9) + _c(4.5, 14, 0.9) + "M8 6h8M8 10h8M8 14h6",
    "srange": "M2.500 10h2.500M9 10h2M15 10h2.500" + _c(7, 10, 2) + _c(13, 10, 2),
    "senc": "M3.500 3.500v13M7 5.500v9M10.500 7.500v5M13.500 8.500h3v3h-3z",
    "sflow": "M3 16c5 0 4-6 7-6s2-6 7-6M14.500 2.500L17 4l-2 2",
    "sroute": "M3 4h14v9.500H3zM7 16.500h6M10 13.500v3",
    "ssmoke": "M8 3h4M8.500 3v5.500l-4 7c-.400.800.100 1.500 1 1.500h9c.900 0 1.400-.700 1-1.500l-4-7V3M6.500 12.500h7",
    "sdry": "M6 4.500H4.500v12h11v-12H14M7.500 3h5v3h-5zM7.500 11l2 2 3.500-4",
    "schain": "M8.500 11.500l3-3M9.500 6.500l1-1a3 3 0 014.200 4.200l-1 1M10.500 13.500l-1 1a3 3 0 01-4.200-4.200l1-1",
    "snet": _c(4, 4.5, 1.3) + _c(4, 10, 1.3) + _c(4, 15.5, 1.3) + _c(16, 7, 1.3) + _c(16, 13, 1.3)
            + "M5.300 4.800l9.400 1.900M5.300 5l9.400 7.500M5.300 10l9.400-2.700M5.300 10l9.400 2.700M5.300 15l9.400-7.500M5.300 15.200l9.400-1.900",
    "sres": "M3.500 3.500v13h13M7 13.500v-4M10.500 13.500v-7M14 13.500v-5",
    "sexp": "M10 12.500V3M6.500 6.500L10 3l3.500 3.500M4 10.500v6h12v-6",
})
SUBICON_TABLE = [   # step, substep (its name on the page), icon key, what the icon depicts
    ("proc", "Recording", "srec", "a multi-electrode array: a square with four electrodes"),
    ("proc", "Detection", "sdet", "a trace crossing a threshold line, its spike's peak marked"),
    ("proc", "Regions", "regions", "three squares and a circle: electrodes grouped into regions"),
    ("proc", "Preprocessing", "sprep", "a funnel: the signal filtered"),
    ("sim", "Folder", "sfold", "a folder"),
    ("sim", "Listing", "slist", "a bulleted list: what the folder holds"),
    ("arch", "Ranges", "srange", "a slider with two heads: a range from its minimum to its maximum"),
    ("arch", "GP’s search", "search", "a target with its cross-hairs: the search"),
    ("arch", "Training", "train", "a loss curve falling on its axes"),
    ("arch", "Encoder", "senc", "columns that shorten into a small block: the window reduced to the embedding"),
    ("arch", "Flow", "sflow", "an S-shaped curve with an arrowhead: a monotonic transform"),
    ("run", "Route", "sroute", "a screen on its stand: where the run happens"),
    ("run", "Smoke tests", "ssmoke", "a laboratory flask"),
    ("run", "Dry runs", "sdry", "a clipboard with a tick: the plan checked, nothing run"),
    ("run", "Whole chain", "schain", "two chain links"),
    ("results", "Network diagnostics", "rdiag", "a pulse over a scale (V9.2)"),
    ("results", "Posteriors", "rpost", "a density over its axis (V9.2)"),
    ("results", "Embeddings", "remb", "points gathered in two clouds (V9.2)"),
    ("summary", "Networks", "snet", "a small network: three inputs joined to two outputs"),
    ("summary", "Results", "sres", "bars on a pair of axes"),
    ("summary", "Export", "sexp", "an arrow leaving a tray"),
]
# D-242 (V16.2): each step's icon in parts, each part drawn ("draw": its stroke traced from its start, through the path's
# own direction) or shown ("show": its opacity) between two fractions of the animation; at the end every part stands as the
# still icon (the parts together are exactly ICONS[step]). Duration in ms. What it says is in ANIM_WHAT.
ANIM = {
    "proc": (900, [("M2.500 8h3l1.500-4.500 2.500 9 2-6.500 1.500 2h4.500", "draw", 0.0, 0.7), ("M4 17v-2.500", "draw", 0.3, 0.55),
                   ("M8 17v-4", "draw", 0.42, 0.7), ("M12 17v-3", "draw", 0.55, 0.82), ("M16 17v-5", "draw", 0.68, 1.0)]),
    "sim": (800, [(_c(10, 4.5, 2), "show", 0.0, 0.2), (_c(4.5, 14.5, 2), "show", 0.15, 0.35), (_c(15.5, 14.5, 2), "show", 0.3, 0.5),
                  ("M9 6.300l-3.500 6.400", "draw", 0.4, 0.65), ("M6.500 14.500h7", "draw", 0.6, 0.82), ("M14.500 12.700L11 6.300", "draw", 0.78, 1.0)]),
    "arch": (900, [("M3 7.500h3.500v5H3z", "draw", 0.0, 0.28), ("M6.500 10h1.750", "draw", 0.26, 0.36), ("M8.250 4.500h3.500v11h-3.500z", "draw", 0.34, 0.66),
                   ("M11.750 10h1.750", "draw", 0.64, 0.74), ("M13.500 8.500H17v3h-3.500z", "draw", 0.72, 1.0)]),
    "run": (700, [("M6 4l10 6-10 6z", "draw", 0.0, 1.0)]),
    "results": (900, [("M10 16V9", "draw", 0.0, 0.35), ("M10 9L4.500 4.500", "draw", 0.3, 0.7), ("M10 9l5.500-4.500", "draw", 0.3, 0.7), ("M10 9V3", "draw", 0.3, 0.7),
                      (_c(4.5, 4.5, 1.4), "show", 0.65, 0.9), (_c(15.5, 4.5, 1.4), "show", 0.7, 0.95), (_c(10, 3, 1.4), "show", 0.75, 1.0)]),
    "summary": (800, [("M4.500 3.500h11v13h-11z", "draw", 0.0, 0.4), ("M7 7.500h6", "draw", 0.35, 0.6), ("M7 10.500h6", "draw", 0.55, 0.8),
                      ("M7 13.500h3.500", "draw", 0.75, 1.0)]),
}
ANIM_WHAT = {"proc": "the trace is drawn from left to right while the four bars rise one after the other",
             "sim": "the network's three nodes appear in turn, then its three links are drawn round it",
             "arch": "a pass through the network: the three blocks and the two links between them are drawn from left to right",
             "run": "the play mark is traced round from its first corner",
             "results": "the stem grows, then the three branches fan out and their ends appear",
             "summary": "the page is outlined, then its three lines are written one after the other"}
def _mix_hex(a, b, t):
    """t of colour a and 1 - t of colour b, in sRGB ('#rrggbb')."""
    A, B = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(round(A[i] * t + B[i] * (1 - t)) for i in range(3))


def kit_build_mod():
    sys.path.insert(0, os.path.join(PROTO, "shared", "kit")); import kit_build
    return kit_build


def project_json():
    """U4: the kit's ONE illustrative project, inlined as KIT_PROJECT."""
    return json.dumps(kit_build_mod().illustrative_project(), ensure_ascii=True, separators=(",", ":"))


def waves_js():
    """The waves module (D-249, V18): frames/loading/waves.js with its palettes, as gen_loading gives it (read only)."""
    sys.path.insert(0, os.path.join(PROTO, "loading"))
    import gen_loading
    js = gen_loading.waves_script()
    # the films' palettes (film_palettes.json): known to the waves and the page by the palette prop only, never in Settings
    js += "\nObject.assign(Waves.palettes, %s);\n" % json.dumps(FILM_PAL, separators=(",", ":"), sort_keys=True)
    assert "</script" not in js and "{{" not in js
    return js


def anim_data():
    """ANIM for the frame: {step: {ms, parts: [{i, d, kind, t0, t1}]}}."""
    return dict((k, {"ms": ms, "parts": [{"i": i, "d": d, "kind": kd, "t0": a, "t1": b} for i, (d, kd, a, b) in enumerate(parts)]}) for k, (ms, parts) in ANIM.items())


for _k, (_ms, _parts) in ANIM.items():
    assert 600 <= _ms <= 1000, _k
    assert all(0 <= a < b <= 1 for _, _, a, b in _parts) and max(b for _, _, _, b in _parts) == 1.0, _k


def state_colours():
    """D-242 (GD9 on the front page): the four states of a step or a substep told apart by COLOUR alone. Per palette the
    tokens are chosen among the palette's own (shared/palettes.json): done = accent or ok, needs attention = flag, blocked =
    muted, accent3 or accent2, not started = muted mixed 32 % into the ground; the combination kept is the one whose
    smallest OKLab distance (x 100) between two states, in normal vision and simulated deuteranopia and protanopia
    (Machado 2009, severity 1), is largest. The icon on a dot is in the ink that contrasts with it (>= 4.5:1, asserted).
    Returns {palette: {state: (fill, ink)}} and the measures, printed when the frame is generated."""
    import itertools
    import math
    P = json.loads(_read(os.path.join(PROTO, "shared", "palettes.json")))["palettes"]
    P.update(FILM_PAL)

    def rgb(h):
        h = h.lstrip("#")
        return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]

    def hx(c):
        return "#%02X%02X%02X" % tuple(int(round(max(0, min(1, x)) * 255)) for x in c)

    def lin(x):
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    def gam(x):
        return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055

    def lum(h):
        r, g, b = [lin(x) for x in rgb(h)]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def con(a, b):
        la, lb = sorted([lum(a), lum(b)])
        return (lb + 0.05) / (la + 0.05)

    def oklab(h):
        r, g, b = [lin(x) for x in rgb(h)]
        l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
        m_ = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
        s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
        return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_, 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
                0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)
    DEU = [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]
    PRO = [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]

    def sim(h, M):
        if M is None:
            return h
        r = [lin(x) for x in rgb(h)]
        return hx([gam(max(0, min(1, sum(M[i][j] * r[j] for j in range(3))))) for i in range(3)])

    def mix(a, b, t):
        A, B = rgb(a), rgb(b)
        return hx([A[i] * t + B[i] * (1 - t) for i in range(3)])
    out, meas = {}, {}
    for k in list(G.ORDER) + list(FILM_PAL):
        p = P[k]
        dark = p["ground"].upper() == "#000000"
        best = None
        for dn, bl in itertools.product(("accent", "ok"), ("muted", "accent3", "accent2")):
            S = {"done": p[dn], "attn": p["flag"], "blocked": p[bl], "todo": mix(p["muted"], p["ground"], 0.32)}
            ks = list(S)
            worst = min((100 * math.dist(oklab(sim(S[a], M)), oklab(sim(S[b], M))), a + "/" + b + "/" + nm)
                        for nm, M in (("normal", None), ("deuteranopia", DEU), ("protanopia", PRO)) for i, a in enumerate(ks) for b in ks[i + 1:])
            if best is None or worst[0] > best[0][0]:
                best = (worst, dn, bl, S)
        S = best[3]
        ink = {s: ("#000000" if dark else p["ground"]) for s in S}
        ink["todo"] = p["ink"]
        for s in S:
            assert con(S[s], ink[s]) >= 4.5, (k, s)
        out[k] = {s: (S[s], ink[s]) for s in S}
        meas[k] = "done = %s, blocked = %s; smallest distance %.1f (%s); icon contrast %s" % (
            best[1], best[2], best[0][0], best[0][1], ", ".join("%s %.1f" % (s, con(S[s], ink[s])) for s in S))
    return out, meas


# the films' palettes (the user, 2026-12-15): reachable through the frame's palette prop only; NOT in G.ORDER (so not in
# Settings, the boards or the remembered palette), not in shared/palettes.json, names.json or the kit
FILM_PAL = json.loads(_read(os.path.join(HERE, "film_palettes.json")))["palettes"]
for _k, _p in FILM_PAL.items():
    G.PALETTES.setdefault(_k, dict(label=_p["label"], ground=_p["ground"], surface=_p["surface"], line=_p["line"], ink=_p["ink"], muted=_p["muted"],
                                   accent=_p["accent"], on_accent=_p["on"], flag=_p["flag"], mark=_p["accent"]))
STCOL, STCOL_MEAS = state_colours()


def _ticks(rows, n, x0, x1, y0, dy, seed):
    r = random.Random(seed)
    out = ""
    for i in range(rows):
        for _ in range(n):
            out += "M%.1f %.1fv%.1f" % (r.uniform(x0, x1), y0 + i * dy, dy * 0.6)
    return out


# small previews of the elements a layout can hold, 60 x 34
PREVIEWS = {
    "probe": "".join(_c(12 + 9 * i, 6 + 7.5 * j, 2.2) for i in range(5) for j in range(4)),
    "raster": _ticks(6, 9, 4, 56, 4, 4.6, 3),
    "single": _ticks(1, 14, 4, 56, 5, 8, 5) + "M4 30v-6M10 30v-10M16 30v-4M22 30v-12M28 30v-7M34 30v-3M40 30v-9M46 30v-13M52 30v-5",
    "regions": "M6 5h14v10H6zM24 5h14v10H24zM6 19h14v10H6z" + _c(47, 17, 7),
    "prep": "M6 30v-8M12 30v-14M18 30v-10M24 30v-20M30 30v-12M36 30v-6M4 8c8 0 10 6 16 6s8-10 14-10 10 12 22 12",
    "model": "M8 4v26h46M10 28l40-22M10 28c16-3 26-10 40-22",
    "run": "M4 9h26M4 15h16M38 6h14a6 6 0 010 12H38a6 6 0 010-12zM4 27h52",
    "result": "M6 7h30M14 12h34M10 17h22M20 22h30M6 27h26" + _c(20, 7, 1.6) + _c(32, 12, 1.6) + _c(18, 17, 1.6) + _c(38, 22, 1.6) + _c(16, 27, 1.6),
    "windows": "".join("M%d %dc3 0 3-9 6-9s3 9 6 9" % (4 + 19 * i, 14 + 15 * j) for i in range(3) for j in range(2)),
    "expert": "M5 6h30M5 11h44M5 16h22M5 21h38M5 26h28",
    "author": "M5 8h18M31 8h24M5 17h32M45 17h10M5 26h8M21 26h34" + _c(27, 8, 3) + _c(41, 17, 3) + _c(17, 26, 3),
    "summary": "M5 4h22v12H5zM33 4h22v12H33zM5 21h50M5 26h34",
    "job": "M5 6h50M5 6h28M6 30c5-16 14-17 22-17s14 6 26 6",
    "load": "M6 6h20v22H6zM34 6h20v22H34zM16 12v8M13 17l3 3 3-3M44 12v8M41 17l3 3 3-3",
    "route": "M4 17h52M8 17c6-12 14-12 20 0M32 17c6-12 14-12 20 0" + _c(8, 17, 2) + _c(28, 17, 2) + _c(52, 17, 2),
    "arch": "M4 22v6M7 20v8M10 16v12M13 16v12M16 10v18M19 10v18M22 6v22M30 17h4" + "".join("M%d 11h4v12h-4z" % (37 + 6 * i) for i in range(3)),
    "results": "M8 28c4 0 5-18 10-18s6 18 10 18" + _c(40, 12, 1.6) + _c(44, 16, 1.6) + _c(48, 11, 1.6) + "M4 30h52M36 22h18M36 26h12",
    "proc": _ticks(4, 9, 4, 56, 4, 4.6, 7) + "M4 30c6 0 8-8 12-8s6 6 10 6 6-10 12-10 8 12 18 12",
}


# ------------------------------------------------------------------ the logo (D-197; ported from logo_video3.py of 2026-11-28, four forms since 2026-11-29)
# Four forms of one cloud of points, looping: the probe and the raster of rounds 1-2 (the same seeded generator as the
# earlier frame's _logoInit, here in Python), the network (the encoder and the flow together), the posterior as a Fibonacci
# lattice pushed through its map (the density of points is the density); then back to the probe. The ending of
# logo_video3.py (the estimates or the network it describes) is dropped: it repeated the posterior.
# The network form is drawn by two kinds of point. The STRUCTURE (the palette's ink) stands still from its arrival:
# the encoder as columns whose height shrinks while their width grows (the window's length traded for channels), the
# summary as a small ring, the flow as a chain of transforms that widens towards the output. The TRAVELLERS (the
# palette's accent) are the forward pass: they sweep into the input column and pass through the network together, stage
# by stage, on one stage clock (each stage a blend of a uniform and a minimum-jerk step: the wave slows at every column
# without stopping), each along a natural cubic spline through its nodes; out of the output column they are projected
# onward to the right into the posterior's shape beside the network, while the whole scene pans left (one rigid eased
# translation of the structure, the targets with it) by exactly what brings that posterior to its own place, the centre.
# The structure slides on out of the square (the pan's tail, then a steady slide), fading as it reaches the left edge;
# then, invisible, each of its points is put on its posterior slot and fades in there, densest slots first, so the
# distribution fills in where it stands; the travellers' colour eases to the posterior's. Positions, velocities and
# accelerations are continuous over the loop wherever a point is visible; a point jumps only at opacity exactly 0.
# The slots of each form are assigned to the points by optimal assignment round the loop (scipy.optimize.linear_sum_assignment,
# coordinate descent against both neighbours); the network -> posterior map is itself two optimal assignments (the
# travellers' exits onto every fourth slot of the posterior's lattice beside the network, the structure's shifted nodes
# onto the rest). The motion
# elsewhere is the minimum-jerk profile 10u^3 - 15u^4 + 6u^5 with each point's delay and duration, a divergence-free swirl
# that vanishes at both ends, and a small drift (off while the structure stands). Everything is precomputed here and
# inlined as data; the frame only interpolates. Illustrative: nothing in the logo is computed from data.
LOGO_HOLD, LOGO_MOVE, LOGO_DMIN, LOGO_JIT = 0.6, 2.4, 1.5, 0.3        # a form's hold and the move to the next [s]
LOGO_SWIRL, LOGO_DRIFT = 3.0, 0.4
LOGO_N, LOGO_NTRAV = 512, 128                                         # points; travellers of the network form (a quarter)
LOGO_NET_SPAN = 6.0                                                   # the network's segment, its move in excluded [s]
LOGO_P0, LOGO_DJ = 5.94, 0.05                                          # the pass begins [s of the loop]; per-traveller delay, at most [s]
LOGO_H, LOGO_DIP = 0.36, 0.35                                          # one stage of the pass [s]; speed at a node, in stages per stage time
LOGO_HP, LOGO_GAP = 1.2, 3.0                                           # the projection [s]; gap between the network and the posterior beside it
LOGO_BEAT = 0.25                                                       # the pan ends a beat after the last landing [s]
LOGO_EXLEAD, LOGO_V2, LOGO_TA2 = 0.5, 40.0, 0.5                        # the structure's slide on out: starts before the pan's end [s], speed, ramp
LOGO_XF0, LOGO_XF1 = 8.0, -2.0                                         # once the pan starts, a structure point fades out from x = XF0 to XF1
LOGO_F0LEAD, LOGO_FS, LOGO_FD = 0.25, 1.4, 0.6                         # the fill: starts before the pan's end, spread of starts, each fade-in [s]


def _logo_old():
    """The probe and the raster of rounds 1-2 and the points' looks: the JS generator of the earlier frame
    (_logoInit: LCG 1664525 / 1013904223 from 20261128, Box-Muller), replayed draw for draw."""
    import math
    st = [20261128]

    def rnd():
        st[0] = (st[0] * 1664525 + 1013904223) & 0xFFFFFFFF
        return st[0] / 4294967296.0

    def gs():
        a = math.sqrt(-2 * math.log(1 - rnd()))
        return a * math.cos(6.283185307 * rnd())

    def cl(v):
        return max(4.0, min(96.0, v))
    N = LOGO_N
    probe = []
    for i in range(N):
        e, a = i >> 3, (i & 7) * math.pi / 4
        probe.append([12.5 + 10.714 * (e % 8) + 2.3 * math.cos(a), 12.5 + 10.714 * (e >> 3) + 2.3 * math.sin(a)])
    bursts, raster = [17, 39, 60, 84], []
    for i in range(N):
        row, k = i >> 5, i & 31
        b = k % 4 if k < 24 else -1
        raster.append([cl(bursts[b] + 1.9 * gs() if b >= 0 else 6 + 88 * rnd()), 14 + 4.8 * row])
    for i in range(N):                       # the trace's noise (round 1-2's third form), drawn to keep the sequence
        gs()
    for i in range(N):                       # the samples of round 1-2's posterior, likewise
        gs()
        gs()
    pts = []
    for i in range(N):
        r = 1.7 if rnd() < 0.14 else 1.0
        acc = rnd() < 0.07
        o = float("%.2f" % (0.55 + 0.45 * rnd()))
        d = int(math.floor(650 * rnd()))
        pts.append((r, acc, o, d))
    return probe, raster, pts


def _logo_alloc(total, weights):
    import numpy as np
    q = total * np.asarray(weights, float) / np.sum(weights)
    c = np.floor(q).astype(int)
    c[np.argsort(q - c)[::-1][: total - c.sum()]] += 1
    return c


def _logo_network():
    """The network form: structure slots (still), and for each traveller its waypoints, one node per stage, input to
    output. Returns (structure (Ns, 2), waypoints (Nt, stages, 2), stage names)."""
    import numpy as np
    N, NT = LOGO_N, LOGO_NTRAV
    NS = N - NT
    # stages: (x of the first sub-column, height, sub-columns); the encoder's funnel, then the flow widening to the output
    enc = [(8.0, 72.0, 1), (18.0, 54.0, 2), (29.0, 38.0, 3), (40.0, 24.0, 4)]
    flow = [(61.0, 26.0, 2), (73.0, 42.0, 2), (86.0, 60.0, 2)]
    dx, ring_c, ring_r, ring_n = 2.2, (52.0, 50.0), 3.4, 12
    cols = enc + flow
    lengths = [h * m for (_, h, m) in cols]
    counts = _logo_alloc(NS - ring_n, lengths)
    stages, struct = [], []
    for (x0, h, m), c in zip(cols, counts):
        per = _logo_alloc(c, [1.0] * m)                       # points per sub-column
        nodes = []
        for j in range(m):
            n = int(per[j])
            nodes += [[x0 + dx * j, 50.0 - h / 2 + h * (k + 0.5) / n] for k in range(n)]
        stages.append(np.array(nodes))
        struct += nodes
    ring = np.array([[ring_c[0] + ring_r * np.cos(2 * np.pi * k / ring_n + np.pi / 2),
                      ring_c[1] + ring_r * np.sin(2 * np.pi * k / ring_n + np.pi / 2)] for k in range(ring_n)])
    stages.insert(len(enc), ring)
    struct += ring.tolist()
    struct = np.array(struct)
    assert len(struct) == NS
    # the travellers: at each stage a node, the nodes of a stage shared out evenly among the travellers in the order of their
    # height (so the pulse keeps its shape), with a small local shuffle so the paths fan out from node to node; the ring's
    # nodes are taken in the order of their angle, from top to bottom on the right half and the left half alike
    rng = np.random.default_rng(20261129)
    way = np.zeros((NT, len(stages), 2))
    for s, nodes in enumerate(stages):
        order = np.argsort(nodes[:, 1] + 1e-3 * nodes[:, 0], kind="stable")      # nodes from top to bottom
        rank = np.floor((np.arange(NT) + 0.5) * len(nodes) / NT).astype(int)      # traveller t (by height) -> node rank
        if s > 0:
            jit = np.argsort(np.arange(NT) + rng.uniform(-3.0, 3.0, NT), kind="stable")
            rank = rank[jit]
        way[:, s] = nodes[order[rank]]
    return struct, way


def _logo_forms():
    """The four forms as (entry slots (N, 2), exit slots (N, 2), tint per slot, structure flag per slot)."""
    import numpy as np
    from scipy.stats import norm
    N = LOGO_N

    def centre(p):
        return p + (50.0 - 0.5 * (p.min(0) + p.max(0)))

    def posterior():
        i = np.arange(N)
        u = 0.02 + 0.96 * np.stack([(i + 0.5) / N, np.mod(i * (np.sqrt(5) - 1) / 2, 1.0)], 1)
        a, b = norm.ppf(u[:, 0]), norm.ppf(u[:, 1])
        return centre(np.stack([50 + 15 * a, 64 - 9.5 * a * a + 6 * b], 1))

    probe, raster, _ = _logo_old()
    struct, way = _logo_network()
    NS = len(struct)
    entry = np.concatenate([struct, way[:, 0]])
    exit_ = np.concatenate([struct, way[:, -1]])
    allp = np.concatenate([struct, way.reshape(-1, 2)])
    shift = 50.0 - 0.5 * (allp.min(0) + allp.max(0))
    z, one = np.zeros(N), np.ones(N)
    tint_net = np.concatenate([np.zeros(NS), np.ones(N - NS)])
    still_net = np.concatenate([np.ones(NS), np.zeros(N - NS)])
    pr, ra, po = centre(np.array(probe)), centre(np.array(raster)), posterior()
    forms = [(pr, pr, z, z), (ra, ra, z, z), (entry + shift, exit_ + shift, tint_net, still_net), (po, po, z, z)]
    return forms, _logo_mono_fix(way + shift), NS


def _logo_mono(w):
    """Whether the natural cubic spline in sigma through a traveller's nodes goes monotonically to the right."""
    import numpy as np
    from scipy.interpolate import CubicSpline
    x = CubicSpline(np.arange(8.0), np.round(w, 2), bc_type="natural")(np.linspace(0, 7, 1401))[:, 0]
    return bool(np.all(np.diff(x) >= -1e-9))


def _logo_mono_fix(way):
    """A few travellers' splines (3 of 128) bend back in x between two close columns; for each, exchange its node of a
    stage with another traveller's node of the same stage (the nodes lit stay the same) until both go to the right."""
    way = way.copy()
    for t in range(len(way)):
        if _logo_mono(way[t]):
            continue
        done = False
        for st in range(1, 7):
            for u in sorted(range(len(way)), key=lambda u: abs(way[u, st, 1] - way[t, st, 1])):
                if u == t:
                    continue
                w2 = way.copy()
                w2[[t, u], st] = w2[[u, t], st]
                if _logo_mono(w2[t]) and _logo_mono(w2[u]):
                    way, done = w2, True
                    break
            if done:
                break
        assert done, "no exchange makes traveller %d monotone" % t
    return way


def _logo_paths(way, Ps, Tin):
    """Each traveller's path in the structure's frame, parametrised by its stage index sigma: a natural cubic spline (C2)
    with knots at sigma = 0..7 on its eight nodes, then for sigma in [7, 8] a quintic Hermite segment from the output node
    (the spline's slope there, zero curvature) on to its slot of the posterior beside the network, Ps (slope Ps - w7, zero
    curvature): one C2 curve, onward to the right. Returns the knots (NT, 8, 2), their second derivatives (NT, 8, 2) and
    the end slopes V0, V1 (NT, 2) and the velocity at the input node in the move in's own time, Vin (NT, 2), all from the
    rounded knots."""
    import numpy as np
    from scipy.interpolate import CubicSpline
    Q, M, V0, V1, VI = [], [], [], [], []
    for t in range(len(way)):
        q = np.round(way[t], 2)
        cs = CubicSpline(np.arange(8.0), q, bc_type="natural")
        Q.append(q)
        M.append(np.round(cs(np.arange(8.0), 2), 10))
        V0.append(np.round(cs(7.0, 1), 10))
        V1.append(np.round(Ps[t] - q[-1], 10))
        VI.append(np.round(cs(0.0, 1) * (LOGO_DIP / LOGO_H) * Tin[t], 10))
    return np.array(Q), np.array(M), np.array(V0), np.array(V1), np.array(VI)


def logo_data():
    """The forms, the optimal assignments round the loop (logo_video3.match) as one permutation per form, the motion's
    per-point delays, durations, swirl waves and drift (logo_video3.Motion), and the network phase: the travellers' paths
    and start times, the structure's slide out and its reappearance order, rounded for inlining."""
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    forms, way, NS = _logo_forms()
    K, N = len(forms), LOGO_N
    NT = way.shape[0]
    A = [f[0] for f in forms]                    # entry slots
    B = [f[1] for f in forms]                    # exit slots
    post = A[3]

    def sq(p, q):
        return ((p[:, None] - q[None]) ** 2).sum(-1)
    # the posterior forms beside the network, on its right, GAP units past its last column; the scene then pans left by X,
    # which brings it to its own place, the posterior form at the centre
    X = float(np.round(A[2][:, 0].max() + LOGO_GAP - post[:, 0].min(), 2))
    # the network -> posterior map (fixed): the travellers' exits onto a quarter of the posterior's slots beside the network
    # (every fourth of its Fibonacci lattice, spread over the whole crescent with the posterior's density), by optimal
    # assignment; the structure's points onto the remaining slots in the order of the fill (below)
    Qs = np.arange(0, N, N // NT)
    rest = np.setdiff1d(np.arange(N), Qs)
    shiftv = np.array([X, 0.0])
    _, ct = linear_sum_assignment(sq(way[:, -1], post[Qs] + shiftv))
    # the pass's clock (needed for the pan's times): each traveller's delay, seeded
    tin = LOGO_HOLD + LOGO_MOVE + LOGO_HOLD
    rng2 = np.random.default_rng(20261129)
    dj = np.round(rng2.uniform(0.0, LOGO_DJ, NT), 3)
    ts = np.round(LOGO_P0 + dj, 3)
    tpan0 = LOGO_P0 + 7 * LOGO_H                 # the pan: from the moment the wave leaves the output column ...
    tpan1 = float(ts.max() + 7 * LOGO_H + LOGO_HP + LOGO_BEAT)   # ... to a beat after the last landing, the posterior carried to the centre
    ex0, F0 = round(tpan1 - LOGO_EXLEAD, 4), round(tpan1 - LOGO_F0LEAD, 4)

    def slide(t):                                # the structure's translation: the pan, plus its slide on out (the frame's _lgSlide)
        def mj(u):
            u = min(1.0, max(0.0, u))
            return u ** 3 * (10 - 15 * u + 6 * u * u)
        tau = t - ex0
        ex = 0.0 if tau <= 0 else LOGO_TA2 * (tau / LOGO_TA2) ** 4 * (2.5 - 3 * tau / LOGO_TA2 + (tau / LOGO_TA2) ** 2) if tau < LOGO_TA2 else LOGO_TA2 / 2 + tau - LOGO_TA2
        return -X * mj((t - tpan0) / (tpan1 - tpan0)) - LOGO_V2 * ex
    # each structure node's moment of vanishing (its x reaches XF1), by bisection
    tvan = np.zeros(NS)
    for j in range(NS):
        lo, hi = tpan0, tpan1 + 10.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if A[2][j, 0] + slide(mid) > LOGO_XF1 else (lo, mid)
        tvan[j] = hi
    # the fill: the remaining slots in the order of the posterior's density (the posterior form is the image of a standard
    # normal pair (a, b) under x = 50 + 15a, y = 64 - 9.5a^2 + 6b, whose Jacobian is constant, so its density at a slot is
    # proportional to exp(-(a^2 + b^2) / 2): densest first is smallest a^2 + b^2); the structure points
    # reappear in that order
    from scipy.stats import norm as _norm
    ii = np.arange(N)
    uu = 0.02 + 0.96 * np.stack([(ii + 0.5) / N, np.mod(ii * (np.sqrt(5) - 1) / 2, 1.0)], 1)
    rr2 = _norm.ppf(uu[:, 0]) ** 2 + _norm.ppf(uu[:, 1]) ** 2
    # each structure point keeps the slot it had (optimal assignment from its shifted node), so the loop's assignments and
    # every motion before and after are unchanged; it reappears there at its slot's turn in the density order
    _, cs_ = linear_sum_assignment(sq(A[2][:NS] - shiftv, post[rest]))
    Mmap = np.empty(N, int)
    Mmap[:NS], Mmap[NS:] = rest[cs_], Qs[ct]
    rank = np.empty(NS)
    rank[np.argsort(rr2[Mmap[:NS]], kind="stable")] = np.arange(NS)
    fin_node = np.round(F0 + LOGO_FS * rank / (NS - 1), 4)
    late = tvan + 0.02 - fin_node
    assert np.all(late <= 0), "a structure point would reappear before it has vanished: %d, worst %.3f s" % ((late > 0).sum(), late.max())

    # the loop: probe (identity) -> raster (perm1) -> network (perm2) -> posterior (Mmap o perm2) -> probe, by coordinate
    # descent on the sum of squared displacements, each step an optimal assignment against both neighbours
    perm = [np.arange(N), None, None, None]
    _, perm[1] = linear_sum_assignment(sq(A[0], A[1]))
    _, perm[2] = linear_sum_assignment(sq(B[1][perm[1]], A[2]))

    def placed():
        PA = [A[0], A[1][perm[1]], A[2][perm[2]], post[Mmap[perm[2]]]]
        PB = [B[0], B[1][perm[1]], B[2][perm[2]], post[Mmap[perm[2]]]]
        return PA, PB

    def total():
        PA, PB = placed()
        return sum(((PA[(k + 1) % K] - PB[k]) ** 2).sum() for k in range(K))
    hist = [total()]
    for _ in range(12):
        PA, PB = placed()
        _, perm[1] = linear_sum_assignment(sq(PB[0], A[1]) + sq(PA[2], B[1]))
        PA, PB = placed()
        _, perm[2] = linear_sum_assignment(sq(PB[1], A[2]) + sq(A[0], post[Mmap]))
        hist.append(total())
        if hist[-2] - hist[-1] < 1e-6 * hist[-2]:
            break
    perm[3] = Mmap[perm[2]]
    PA, PB = placed()
    _, _, look = _logo_old()
    J = np.array([q[3] for q in look], float) / 650.0
    rng = np.random.default_rng(20261130)
    nx, ny = rng.integers(3, 8, N), rng.integers(3, 8, N)
    px, py = rng.uniform(0, 2 * np.pi, N), rng.uniform(0, 2 * np.pi, N)
    dly, dur, waves = [], [], []
    for k in range(K):
        a, b = PB[k], PA[(k + 1) % K]
        xm = 0.5 * (a[:, 0] + b[:, 0])
        g = (xm - xm.min()) / (xm.max() - xm.min())
        L = np.hypot(*(b - a).T)
        f = np.minimum(1.0, L / L.max())
        du = LOGO_DMIN + (LOGO_MOVE - LOGO_DMIN) * f
        dur.append(du)
        dly.append((LOGO_MOVE - du) * ((1 - LOGO_JIT) * g + LOGO_JIT * J))
        ang = rng.uniform(0, 2 * np.pi, 3)
        kk = 2 * np.pi / rng.uniform(35, 60, 3)
        waves.append({"kx": [round(float(v), 5) for v in kk * np.cos(ang)], "ky": [round(float(v), 5) for v in kk * np.sin(ang)],
                      "ph": [round(float(v), 4) for v in rng.uniform(0, 2 * np.pi, 3)]})
    hold = [LOGO_HOLD] * K
    hold[2] = LOGO_NET_SPAN - LOGO_MOVE
    t0 = np.concatenate([[0.0], np.cumsum([h + LOGO_MOVE for h in hold])])
    tin, tout = t0[1] + hold[1], t0[3]
    # the pass: every traveller follows the same stage clock, delayed by at most DJ (seeded), and lands on the input column
    # (its move in from the raster, minimum jerk, ends) the moment its clock starts
    Qk, Mk, V0, V1, VI = _logo_paths(way, post[Qs[ct]] + shiftv, ts - tin)
    inv = np.empty(N, int)
    inv[perm[2]] = np.arange(N)                  # network slot -> point
    for t in range(NT):
        i = inv[NS + t]
        dly[1][i], dur[1][i] = 0.0, ts[t] - tin
    # the structure: slides out with the pan and on, fading as it leaves (frame), and reappears at its posterior slot at fin
    fin = np.full(N, -1.0)
    for j in range(NS):
        fin[inv[j]] = fin_node[j]
    assert tin == float(t0[1] + hold[1]) and fin.max() + LOGO_FD <= tout
    dly[2], dur[2] = np.zeros(0), np.zeros(0)    # the network's own phase replaces the generic move
    still_at = [int(t % 8) for t in range(NT)]

    def r2(a):
        return [round(float(v), 2) for v in np.asarray(a).ravel()]

    def r3(a):
        return [round(float(v), 3) for v in np.asarray(a).ravel()]
    return {"N": N, "K": K, "hold": [round(h, 3) for h in hold], "move": LOGO_MOVE, "swirl": LOGO_SWIRL, "drift": LOGO_DRIFT,
            "A": [r2(a) for a in A], "B": [r2(b) for b in B],
            "perm": [[int(v) for v in p] for p in perm],
            "dly": [r3(d) for d in dly], "dur": [r3(d) for d in dur], "waves": waves,
            "nx": [int(v) for v in nx], "ny": [int(v) for v in ny], "px": r3(px), "py": r3(py),
            "r": [q[0] for q in look], "acc": [1 if q[1] else 0 for q in look], "o": [q[2] for q in look],
            "net": {"k": 2, "ns": NS, "nt": NT, "tin": round(float(tin), 3), "tout": round(float(tout), 3),
                    "p0": LOGO_P0, "H": LOGO_H, "dip": LOGO_DIP, "Hp": LOGO_HP, "X": X, "pan0": round(float(tpan0), 4), "pan1": round(float(tpan1), 4),
                    "ts": r3(ts), "q": [r2(q) for q in Qk], "M": [[round(float(v), 10) for v in m.ravel()] for m in Mk],
                    "V0": [[float(v) for v in x] for x in V0], "Vin": [[float(v) for v in x] for x in VI], "V1": [[float(v) for v in x] for x in V1],
                    "ex0": ex0, "V2": LOGO_V2, "ta2": LOGO_TA2, "xf0": LOGO_XF0, "xf1": LOGO_XF1, "F0": F0, "Fs": LOGO_FS, "fd": LOGO_FD,
                    "fin": [float(v) for v in fin], "r2": [round(float(v), 5) for v in rr2], "map": [int(v) for v in Mmap],
                    "sub": [int(v) for v in Qs], "still": still_at},
            "cost": [round(float(h), 1) for h in hist]}


def _logo_cached():
    """logo_data(), or its result read back from the file named by MAIN_LOGO_CACHE (written there on the first run): the
    node check regenerates the frame with the stub texts, and the logo's assignments take minutes on this machine."""
    path = os.environ.get("MAIN_LOGO_CACHE")
    if path and os.path.exists(path):
        with io.open(path, encoding="utf-8") as fh:
            return json.load(fh)
    out = logo_data()
    if path:
        with io.open(path, "w", encoding="utf-8") as fh:
            json.dump(out, fh)
    return out


LOGO = _logo_cached()


# the frame's player of the logo: canvas 2-D, one requestAnimationFrame loop that stops when the canvas goes, the frame
# unmounts or the page is hidden; the positions are logo_video3.Motion.at, interpolated from the inlined data, and, from the
# raster's departure to the posterior, the network phase (_lgNet)
LOGO_METHODS = r"""
_lgD() { const D = LOGO;
if (!D._PA) { const sl = (S, k) => { const o = new Float64Array(2 * D.N); D.perm[k].forEach((j, i) => { o[2 * i] = S[k][2 * j]; o[2 * i + 1] = S[k][2 * j + 1]; }); return o; };
  D._PA = D.A.map((_, k) => sl(D.A, k)); D._PB = D.B.map((_, k) => sl(D.B, k));
  D._t0 = []; let c = 0; for (let k = 0; k < D.K; k++) { D._t0.push(c); c += D.hold[k] + D.move; } D._T = c;
  const n = D.net; n._tl = n.ts.map((x) => x + 7 * n.H + n.Hp); }
return D; }
// the minimum-jerk profile 10u^3 - 15u^4 + 6u^5 on [0, 1]
_lgMj(u) { u = u < 0 ? 0 : u > 1 ? 1 : u; return u * u * u * (10 - 15 * u + 6 * u * u); }
// a straight move from (ax, ay) to (bx, by) at eased progress e, with the swirl of wave set wv and drift of weight dr
_lgMv(D, i, ax, ay, bx, by, e, wv, dr, W, out) {
const dx = bx - ax, dy = by - ay, lx = ax + dx * e, ly = ay + dy * e;
const L = Math.sqrt(dx * dx + dy * dy), amp = D.swirl * (0.35 + 0.65 * Math.min(1, L / 20)) * Math.sin(Math.PI * e);
let fx = 0, fy = 0;
for (let j = 0; j < 3; j++) { const kx = wv.kx[j], ky = wv.ky[j], kn = Math.sqrt(kx * kx + ky * ky), c = Math.cos(lx * kx + ly * ky + wv.ph[j]);
  fx += c * ky / kn; fy -= c * kx / kn; }
out[0] = lx + amp * 0.5 * fx + dr * Math.cos(D.nx[i] * W + D.px[i]);
out[1] = ly + amp * 0.5 * fy + dr * Math.sin(D.ny[i] * W + D.py[i]); }
// the stage clock of the pass, the same for every traveller: sigma(tau) runs 0..7 through the eight nodes, a stage per H,
// each stage a blend of a uniform and a minimum-jerk step, so the speed dips at every node to DIP (stages per H) without
// stopping (the input node included: the move in arrives at that speed); then 7..8 over Hp, the projection, ending at rest. sigma, its first and its
// second derivative are continuous throughout.
_lgSig(D, tau) {
const n = D.net, H = n.H, d = n.dip, e = (u) => u * u * u * (10 - 15 * u + 6 * u * u);
if (tau <= 0) return d * tau / H;
if (tau < 7 * H) { const k = Math.floor(tau / H), u = tau / H - k; return k + d * u + (1 - d) * e(u); }
const dp = d * n.Hp / H, u = Math.min(1, (tau - 7 * H) / n.Hp), v = 1 - u;
return 7 + e(u) - dp * v * v * v * (-4 + 7 * v - 3 * v * v); }
// traveller t at stage index sg, in the structure's frame: the natural cubic spline through its nodes (sg <= 7), then the
// quintic Hermite segment on to its slot beside the network, (px1, py1)
_lgCurve(D, t, sg, px1, py1, out) {
const n = D.net, q = n.q[t], M = n.M[t];
if (sg <= 7) { const h = Math.min(6, Math.floor(sg)), A = h + 1 - sg, B = 1 - A, ca = (A * A * A - A) / 6, cb = (B * B * B - B) / 6;
  out[0] = A * q[2 * h] + B * q[2 * h + 2] + ca * M[2 * h] + cb * M[2 * h + 2];
  out[1] = A * q[2 * h + 1] + B * q[2 * h + 3] + ca * M[2 * h + 1] + cb * M[2 * h + 3]; return; }
const u = sg - 7, u3 = u * u * u, H5 = u3 * (10 - 15 * u + 6 * u * u), H0 = 1 - H5, H1 = u - u3 * (6 - 8 * u + 3 * u * u), H4 = u3 * (-4 + 7 * u - 3 * u * u);
out[0] = q[14] * H0 + n.V0[t][0] * H1 + n.V1[t][0] * H4 + px1 * H5;
out[1] = q[15] * H0 + n.V0[t][1] * H1 + n.V1[t][1] * H4 + py1 * H5; }
// the pan: the whole scene moves left by X, minimum jerk, while the travellers are projected
_lgPan(D, t) { const n = D.net; return -n.X * this._lgMj((t - n.pan0) / (n.pan1 - n.pan0)); }
// the structure's translation: the pan, and from ex0 on its slide on out of the square (ramp to V2, minimum-jerk ramp)
_lgSlide(D, t) { const n = D.net, tau = t - n.ex0, a = n.ta2, E = (x) => x * x * x * x * (2.5 - 3 * x + x * x);
return this._lgPan(D, t) - n.V2 * (tau <= 0 ? 0 : tau < a ? a * E(tau / a) : a / 2 + tau - a); }
// the network phase, from the raster's departure (net.tin) to the posterior's moment (net.tout): the points come in from
// the raster; the travellers pass through the standing structure in step, stage by stage, and are projected onward to
// the right, into the posterior beside it, while the scene pans left until that posterior stands at the centre; the
// structure slides on out of the square, fading (from x = xf0 to xf1, once the pan has begun); then, invisible, each of
// its points is put on its posterior slot and fades in there, densest slots first (vis: opacity factor; sz: size factor)
_lgNet(D, t) {
const N = D.N, n = D.net, a = D._PB[1], b = D._PA[2], c = D._PA[3], W = 2 * Math.PI * t / D._T, q = [0, 0], pan = this._lgPan(D, t);
const x = new Float64Array(N), y = new Float64Array(N), tint = new Float64Array(N), m = new Float64Array(N), vis = new Float64Array(N).fill(1), sz = new Float64Array(N).fill(1);
const sl = this._lgSlide(D, t), ez = this._lgMj((t - n.pan1) / (n.tout - n.pan1));             // after the pan: the travellers' drift and colouring ease in
for (let i = 0; i < N; i++) { const j = D.perm[2][i], tr = j >= n.ns, tt = j - n.ns, ac = D.acc[i];
  if (tr && t >= n.ts[tt]) {
    if (t < n._tl[tt]) { this._lgCurve(D, tt, this._lgSig(D, t - n.ts[tt]), c[2 * i] + n.X, c[2 * i + 1], q); x[i] = q[0] + pan; y[i] = q[1]; tint[i] = 1; m[i] = 1; }
    else { const dr = D.drift * ez;
      x[i] = c[2 * i] + n.X + pan + dr * Math.cos(D.nx[i] * W + D.px[i]); y[i] = c[2 * i + 1] + dr * Math.sin(D.ny[i] * W + D.py[i]); tint[i] = 1 - ez; m[i] = 1 + (ac - 1) * ez; } }
  else if (!tr && t >= n.fin[i]) { const e = this._lgMj((t - n.fin[i]) / n.fd), dr = D.drift * e;
    x[i] = c[2 * i] + dr * Math.cos(D.nx[i] * W + D.px[i]); y[i] = c[2 * i + 1] + dr * Math.sin(D.ny[i] * W + D.py[i]); vis[i] = e; sz[i] = 0.55 + 0.45 * e; m[i] = ac * e; }
  else if (tr) { const u = Math.max(0, Math.min(1, (t - n.tin) / D.dur[1][i])), u3 = u * u * u, H5 = u3 * (10 - 15 * u + 6 * u * u), H4 = u3 * (-4 + 7 * u - 3 * u * u), dr = D.drift * (1 - H5);
    // the move in of a traveller: from rest on the raster into the input column at the pass's own speed (quintic Hermite)
    x[i] = a[2 * i] * (1 - H5) + b[2 * i] * H5 + n.Vin[tt][0] * H4 + dr * Math.cos(D.nx[i] * W + D.px[i]) + pan;
    y[i] = a[2 * i + 1] * (1 - H5) + b[2 * i + 1] * H5 + n.Vin[tt][1] * H4 + dr * Math.sin(D.ny[i] * W + D.py[i]); tint[i] = H5; m[i] = ac + (1 - ac) * H5; }
  else { const e = this._lgMj((t - n.tin - D.dly[1][i]) / D.dur[1][i]);
    this._lgMv(D, i, a[2 * i], a[2 * i + 1], b[2 * i], b[2 * i + 1], e, D.waves[1], D.drift * (1 - e), W, q); x[i] = q[0] + sl; y[i] = q[1];
    if (t >= n.pan0) vis[i] = this._lgMj((x[i] - n.xf1) / (n.xf0 - n.xf1));
    m[i] = ac * (1 - e); } }
return { x, y, tint, m, vis, sz, pan, k: t < D._t0[2] ? 1 : t < n.pan1 ? 2 : 3 };
}
_lgAt(D, t) {
const n = D.net; if (t >= n.tin && t < n.tout) return this._lgNet(D, t);
const N = D.N, K = D.K; let k = 0; while (k < K - 1 && t >= D._t0[k + 1]) k++;
const hk = D.hold[k], tau = t - D._t0[k], a = D._PB[k], b = D._PA[(k + 1) % K], wv = D.waves[k], W = 2 * Math.PI * t / D._T;
const x = new Float64Array(N), y = new Float64Array(N), tint = new Float64Array(N), m = new Float64Array(N), q = [0, 0], vis = new Float64Array(N).fill(1), sz = vis;
for (let i = 0; i < N; i++) { const e = this._lgMj((tau - hk - D.dly[k][i]) / D.dur[k][i]);
  this._lgMv(D, i, a[2 * i], a[2 * i + 1], b[2 * i], b[2 * i + 1], e, wv, D.drift, W, q); x[i] = q[0]; y[i] = q[1]; m[i] = D.acc[i]; }
return { x, y, tint, m, vis, sz, k: tau < hk + D.move / 2 ? k : (k + 1) % K };
}
// the still frame (reduced motion): the network, its structure in place and each traveller on one node of its path
_lgStill(D) {
const N = D.N, net = D.net, k = net.k, x = new Float64Array(N), y = new Float64Array(N), tint = new Float64Array(N), m = new Float64Array(N);
for (let i = 0; i < N; i++) { const j = D.perm[k][i];
  if (j >= net.ns) { const t = j - net.ns, s = net.still[t]; x[i] = net.q[t][2 * s]; y[i] = net.q[t][2 * s + 1]; tint[i] = 1; m[i] = 1; }
  else { x[i] = D._PA[k][2 * i]; y[i] = D._PA[k][2 * i + 1]; } }
const vis = new Float64Array(N).fill(1);
return { x, y, tint, m, vis, sz: vis, k };
}
// a colour as [r, g, b] from '#rgb', '#rrggbb' or 'rgb(...)'; null if it cannot be read
_lgRgb(s) { s = String(s || '').trim(); let mm = /^#([0-9a-f]{3})$/i.exec(s);
if (mm) return mm[1].split('').map((h) => parseInt(h + h, 16));
mm = /^#([0-9a-f]{6})$/i.exec(s); if (mm) return [0, 2, 4].map((o) => parseInt(mm[1].slice(o, o + 2), 16));
mm = /^rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)/i.exec(s); return mm ? [+mm[1], +mm[2], +mm[3]] : null; }
_lgDraw(cv, t, calm) {
if (!cv || !cv.getContext) return 0;
const D = this._lgD(), ctx = cv.getContext('2d'); if (!ctx) return 0;
const w = cv.width, h = cv.height, f = Math.min(w, h) / 100, rr = Math.min(w, h) / 520 * 1.6, p = calm ? this._lgStill(D) : this._lgAt(D, t);
let ink = '#888', acc = '#888';
if (typeof getComputedStyle === 'function') { const cs = getComputedStyle(cv); ink = (cs.getPropertyValue('--ink') || '').trim() || ink; acc = (cs.getPropertyValue('--accent') || '').trim() || acc; }
const ri = this._lgRgb(ink), ra = this._lgRgb(acc);
ctx.clearRect(0, 0, w, h);
for (let pass = 0; pass < 2; pass++) for (let i = 0; i < D.N; i++) {        // the ink first, the accent over it (a lit node shows lit)
  const mi = p.m[i]; if ((mi >= 0.5) !== (pass === 1) || !(p.vis[i] > 0)) continue; ctx.globalAlpha = Math.max(D.o[i], p.tint[i] * 0.85) * p.vis[i];
  ctx.fillStyle = mi <= 0 ? ink : mi >= 1 ? acc : ri && ra ? 'rgb(' + [0, 1, 2].map((z) => Math.round(ri[z] + (ra[z] - ri[z]) * mi)).join(',') + ')' : mi >= 0.5 ? acc : ink;
  ctx.beginPath(); ctx.arc(p.x[i] * f, p.y[i] * f, rr * D.r[i] * p.sz[i], 0, 2 * Math.PI); ctx.fill(); }
ctx.globalAlpha = 1;
return p.k;
}
_lgCalm() { return !!this._still || (typeof window !== 'undefined' && !!window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }   // Motion off in the settings (D-232) as reduced motion
// play: opt = { loop, onEnd, onCalm }; the clock is kept in this._lgClock so the hidden page resumes it
_lgPlay(cv, opt) {
this._lgStop(); if (!cv) return;
const D = this._lgD(), dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1, side = (cv.clientWidth || 520);
cv.width = Math.round(side * dpr); cv.height = Math.round(side * dpr);
this._lgCv = cv; this._lgOpt = opt || {}; this._lgOn = true;
if (this._lgCalm()) { this._lgDraw(cv, 0, true); this._lgOn = false; if (this._lgOpt.onCalm) this._lgOpt.onCalm(); return; }
const raf = typeof requestAnimationFrame === 'function' ? requestAnimationFrame : null;
if (!raf) { this._lgDraw(cv, 0); return; }
this._lgVis = () => { if (typeof document !== 'undefined' && !document.hidden && this._lgOn && !this._lgRaf) { this._lgLast = null; this._lgRaf = raf(this._lgTick); } };
if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('visibilitychange', this._lgVis);
this._lgClock = this._lgClock || 0; this._lgLast = null;
this._lgTick = (now) => {
  this._lgRaf = null; if (!this._lgOn || this._lgCv !== cv) return;
  if (typeof document !== 'undefined' && document.hidden) return;          // resumed by visibilitychange
  if (this._lgLast != null) this._lgClock += Math.min(0.1, (now - this._lgLast) / 1000);
  this._lgLast = now;
  let t = this._lgClock;
  if (t >= D._T) { if (this._lgOpt.loop) { t = t % D._T; this._lgClock = t; } else { this._lgDraw(cv, D._T); this._lgOn = false; if (this._lgOpt.onEnd) this._lgOpt.onEnd(); return; } }
  this._lgK = this._lgDraw(cv, t);
  this._lgRaf = raf(this._lgTick); };
this._lgRaf = raf(this._lgTick);
}
_lgStop() {
this._lgOn = false;
if (this._lgRaf && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(this._lgRaf); this._lgRaf = null;
if (this._lgVis && typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('visibilitychange', this._lgVis); this._lgVis = null;
}
"""


LOGO_JS = r"""
const LOGO = __LOGO__;
class Component extends DCLogic {
__METHODS__
componentWillUnmount() { this._lgStop(); this._lgCv = null; }
renderVals() {
const pal = this.props.palette || 'rose';
if (!this._setCv) this._setCv = (el) => { if (!el) { this._lgStop(); this._lgCv = null; return; }
  if (el !== this._lgCv) this._lgPlay(el, { loop: true }); };
return { palClass: 'pal-' + pal, setCv: this._setCv };
}
}
"""


def logo_canvas(size, ref):
    return ('<canvas ref="{{ %s }}" role="img" aria-label="The sbitool logo: the recording, its spikes, the encoder and the flow, the posterior" '
            'style="display: block; width: min(%dpx, 72vmin); height: min(%dpx, 72vmin); margin: 0 auto"></canvas>' % (ref, size, size))


def logo_board(pal):
    css = G.css()
    body = ('<div class="{{ palClass }}" style="box-sizing: border-box; min-height: 100vh; padding: 48px 24px; font-family: ' + G.SANS + '; background: var(--ground); '
            'color: var(--ink); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 22px">'
            + logo_canvas(520, "setCv") +
            '<div style="font-size: 40px; font-weight: 600; letter-spacing: -0.02em">sbitool</div></div>')
    props = json.dumps({"palette": {"editor": "enum", "options": list(G.ORDER), "default": pal}, "$preview": {"width": 900, "height": 900}})
    js = LOGO_JS.replace("__METHODS__", LOGO_METHODS.strip()).replace("__LOGO__", json.dumps(LOGO, separators=(",", ":")))
    assert "{{" not in js and "</script" not in js
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>The animated logo, palette %s</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700&family=Lora:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<style>
%s
</style>
</helmet>
%s
</x-dc>
<script type="text/x-dc" data-dc-script data-props='%s'>%s</script>
</body>
</html>
""" % (G.PALETTES[pal]["label"], css, body, props, js)


JS = r'''
// the kit's parts used outside a kit layout (kit_build.parts_js(): the palettes, names.json, the spinner, the tours'
// runtime, kit_parts.js and kit_stepper.js), inlined unchanged
/*KITPARTS*/
/*MAIN_TOUR_RT*/
/*EXPLAIN_RT*/
const TOURS = /*TOURS*/;
const XDB = /*EXPLAIN_DB*/;
const EXIDS = __EXIDS__;
const NAMES = __NAMES__;
// U9 (U11): the states' names from shared/names.json, never written here
const STN = NAMES.states;
const SYNTH = __SYNTH__;
const LOGO = __LOGO__;
const ANIMP = __ANIM__;
// D-249 (V18): the waves fill the WHOLE page behind everything, from the first frame of the opening to the page in use:
// frames/loading/waves.js (read only), inlined with its palettes by gen_loading.waves_script() -- global Waves
/*WAVES*/
// the opening's sequence [s] (as frames/loading/gen_loading.py's demo): the logo plays from 0; its points leave at T_ABS (the
// posterior held: the logo's last form) and fly into the wave; the word fades over WORD; the page fades in from the
// absorption's end less PAGE_LEAD over PAGE_IN while the background racks to its blur over FOCUS_MS
const PAL_KEY = 'sbitool.front.palette', PAL_IDS = ['forest', 'teal', 'rose', 'olive'];
const SEQ = { TRAVEL: 8000, T_ABS: 12.2, WORD: 1.0, PAGE_LEAD: 0.3, PAGE_IN: 1.0, FOCUS_MS: 1000 };
// D-246 (U4): the example's names come from the kit's ONE illustrative project (kit_build.illustrative_project(),
// inlined as KIT_PROJECT): the project, the recent ones, the labelled batches with their recordings, the banks, the
// folders offered when a source is added, the model file, the first export set. Every path is an example path.
// (ruling 2 of 2026-12-12) the dialogs' picture of the computer's folders and the folders that can still be added as
// sources come from the kit too (filesystem, candidate_sources)
const KIT_PROJECT = /*PROJECT*/;
// U2: the kit's commit, carried by the kit look's root as data-kit
const KIT_COMMIT_V = /*KITCOMMIT*/;
const KIT_FOLDERS = (() => { const o = {}; Object.keys(KIT_PROJECT.filesystem || {}).filter((d) => d.charAt(0) === '/').forEach((d) => {
  o[d] = {}; KIT_PROJECT.filesystem[d].forEach((e) => { o[d][e.name] = e.kind; }); }); return o; })();
const EXAMPLE = (() => { const P = KIT_PROJECT, B = (q) => ({ label: q.label, path: q.path, recordings: q.n_recordings, cultures: q.n_cultures, format: q.format });
  return { project: P.project, recent: P.recent, folders: KIT_FOLDERS, batches: P.batches.map(B),
    recordingsOfFirst: P.batches[0].recordings.map((r) => r.file), moreBatches: (P.more_batches || []).map(B),
    banks: P.banks.map((q) => ({ label: q.label, path: q.path, campaigns: q.campaigns })), moreBanks: (P.candidate_sources || []).filter((q) => q.kind === 'simulations').map((q) => ({ path: q.path, campaigns: q.campaigns })),
    model: { name: P.model.name, file: P.model.file }, exportSet: P.export_set }; })();
/*SPACE*/
class Component extends DCLogic {
_init() {
this._sp = __SPIKES__;
this._member = __MEMBER__;
this._T = __T__;
}
__TOUR_METHODS__
_ex(id) { this._exF = this._exF || {}; if (!this._exF[id]) { const f = () => this.setState({ ex: id, tourList: false, setOpen: false, pf: false }); f.exId = id; this._exF[id] = f; } return this._exF[id]; }
_exAll() { if (!this._exM) { this._exM = {}; Object.keys(EXIDS).forEach((g) => (EXIDS[g] || []).forEach((id) => { this._exM[id] = this._ex(id); })); } return this._exM; }
_segs(text) {                // "h_{psi}" and "m^{k}" -> segments with sub / sup flags (the builder's pattern)
  const out = [], re = /([_^])\{([^}]*)\}/g; let last = 0, m; text = String(text); for (var _k = 0; _k < 4; _k++) { var _f = text.replace(/([_^]\{[^{}]*)([_^])\{([^{}]*)\}/g, '$1$2$3'); if (_f === text) break; text = _f; }   // a mark inside a mark is flattened: q_{omega_{m}} -> q_{omega_m}
  while ((m = re.exec(text)) !== null) { if (m.index > last) out.push({ t: text.slice(last, m.index), pl: true, sub: false, sup: false });
    out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex; }
  if (last < text.length) out.push({ t: text.slice(last), pl: true, sub: false, sup: false });
  return out; }
// a plain form of a text with marks, for aria-labels: each _{x} or ^{x} becomes x, after a space when it follows a letter
// or a digit and starts with one ("n_{e}" -> "n e", "log_{10} λ_{dsn}" -> "log 10 λ dsn", "1 − β_{1}" -> "1 − β 1")
_plain(text) { text = String(text == null ? '' : text); for (let k = 0; k < 4; k++) { const f = text.replace(/([_^]\{[^{}]*)([_^])\{([^{}]*)\}/g, '$1$2$3'); if (f === text) break; text = f; }
  return text.replace(/([_^])\{([^}]*)\}/g, (q, mk, x, at, all) => (at > 0 && /[\p{L}\p{N}]/u.test(all[at - 1]) && /^[\p{L}\p{N}]/u.test(x) ? ' ' : '') + x); }
_lb(a, v) { let l = 0, h = a.length; while (l < h) { const m = (l + h) >> 1; if (a[m] < v) l = m + 1; else h = m; } return l; }
_count(a, t0, t1) { return this._lb(a, t1 * 100) - this._lb(a, t0 * 100); }
_cv(a, t0, t1) {
const lo = this._lb(a, t0 * 100), hi = this._lb(a, t1 * 100);
if (hi - lo < 4) return NaN;
let s = 0, q = 0; const n = hi - lo - 1;
for (let i = lo + 1; i < hi; i++) { const d = a[i] - a[i - 1]; s += d; q += d * d; }
const m = s / n; const v = q / n - m * m;
return m > 0 ? Math.sqrt(Math.max(0, v)) / m : NaN;
}
__LOGO_METHODS__
// the model builder's search space (builder/space.js, inlined at generation): its axes, default_joint_space, the overrides
_space() { if (!this._S) this._S = builderSpace(); return this._S; }
// the mouse wheel (D-211): on the raster and the single-electrode view it zooms the time window around the pointer's time
// (one notch, 100 px of delta, = x1.25; line and page deltas scaled to it, pixel deltas from a trackpad scale smoothly);
// shift + wheel or a horizontal wheel pans; the window stays inside the recording and at least 1 s long (the shortest the
// zoom to the selected span gives); on the probe it zooms the probe around the pointer (1x to 4x; Fit resets).
// The listener is the element's own, non-passive, so the page scroll is prevented only while the pointer is over a view.
_wheelRef(kind) { this._wr = this._wr || {}; this._wel = this._wel || {};
if (!this._wr[kind]) this._wr[kind] = (el) => { const old = this._wel[kind]; if (old && old.el === el) return;
  if (old && old.el.removeEventListener) old.el.removeEventListener('wheel', old.f); this._wel[kind] = null;
  if (!el || !el.addEventListener) return; const f = (ev) => this._onWheel(kind, ev, el); el.addEventListener('wheel', f, { passive: false }); this._wel[kind] = { el, f }; };
return this._wr[kind]; }
_wheelOff() { Object.keys(this._wel || {}).forEach((k) => { const o = this._wel[k]; if (o && o.el.removeEventListener) o.el.removeEventListener('wheel', o.f); this._wel[k] = null; }); }
_onWheel(kind, ev, el) {
if (ev.preventDefault) ev.preventDefault();
const r = el.getBoundingClientRect(), cl = (v, a, b) => Math.min(b, Math.max(a, v));
const fx = cl((ev.clientX - r.left) / Math.max(1, r.width), 0, 1), fy = cl((ev.clientY - r.top) / Math.max(1, r.height), 0, 1);
const unit = ev.deltaMode === 1 ? 100 / 3 : ev.deltaMode === 2 ? 100 : 1, dy = (ev.deltaY || 0) * unit, dx = (ev.deltaX || 0) * unit, st = this.state || {};
if (kind === 'probe') { const k = st.pzK || 1, ox = st.pzX || 0, oy = st.pzY || 0, k2 = cl(k * Math.pow(1.25, -dy / 100), 1, 4);
  const px = (fx - ox) / k, py = (fy - oy) / k;                                       // the probe's point under the pointer
  this.setState({ pzK: k2, pzX: cl(fx - k2 * px, 1 - k2, 0), pzY: cl(fy - k2 * py, 1 - k2, 0) }); return; }
const T = this._T, v0 = st.v0 == null ? 0 : st.v0, v1 = st.v1 == null ? T : st.v1, w = v1 - v0;
if (ev.shiftKey || Math.abs(dx) > Math.abs(dy)) { const d = Math.abs(dx) > Math.abs(dy) ? dx : dy, n0 = cl(v0 + d / Math.max(1, r.width) * w, 0, T - w);
  this.setState({ v0: n0, v1: n0 + w }); return; }
const tp = v0 + fx * w, w2 = cl(w * Math.pow(1.25, dy / 100), Math.min(1, T), T), n0 = cl(tp - fx * w2, 0, T - w2);
this.setState({ v0: n0, v1: n0 + w2 }); }
componentWillUnmount() { this._wheelOff(); if (this._timer) clearInterval(this._timer); if (this._run) clearInterval(this._run); if (this._rsT) clearInterval(this._rsT);
  this._lgStop(); this._lgCv = null; this._keyOff(); this._tourStop(); this._icoStop(); this._bgOff();
  if (this._onSetKey && typeof window !== 'undefined' && window.removeEventListener) window.removeEventListener('keydown', this._onSetKey); this._onSetKey = null; }
// D-242 (V16.2): the step icons' animations, by the Web Animations API on the icon's own parts (each part traced through
// its stroke, pathLength 1, or faded in), between its two fractions of the step's duration; with no fill after the end, so
// that the icon stands exactly as its still drawing. Nothing plays with Motion off or under reduced motion, nor for a
// blocked step; the page's opening plays the steps one after the other, once
_icoRefFn(k) { this._icoF = this._icoF || {}; this._icoEl = this._icoEl || {};
  if (!this._icoF[k]) this._icoF[k] = (el) => { this._icoEl[k] = el || null; if (el) this._introQ(k); };
  return this._icoF[k]; }
_icoCalm() { const st = this.state || {}; if (st.motion === false) return true;
  return !!(typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
_icoStop() { const A = this._icoAn || {}; Object.keys(A).forEach((k) => (A[k] || []).forEach((a) => { try { a.cancel(); } catch (e) {} })); this._icoAn = {}; }
_icoPlay(k, delay) {
  const el = (this._icoEl || {})[k], f = (this._flowKeys || []).filter((x) => x[0] === k)[0], A = ANIMP[k];
  if (!el || !el.querySelectorAll || !f || f[1] !== 'on' || !A || this._icoCalm()) return 0;
  this._icoAn = this._icoAn || {}; (this._icoAn[k] || []).forEach((a) => { try { a.cancel(); } catch (e) {} }); this._icoAn[k] = [];
  const E = 'cubic-bezier(.45,0,.25,1)';
  Array.prototype.slice.call(el.querySelectorAll('[data-part]')).forEach((p) => { const q = A.parts[+p.getAttribute('data-part')]; if (!q || !p.animate) return;
    const kf = q.kind === 'draw' ? [{ strokeDasharray: '1 1', strokeDashoffset: 1, opacity: 0, offset: 0 }, { strokeDasharray: '1 1', strokeDashoffset: 1, opacity: 0, offset: q.t0 },
        { strokeDasharray: '1 1', strokeDashoffset: 1, opacity: 1, offset: Math.min(q.t1, q.t0 + 0.001), easing: E }, { strokeDasharray: '1 1', strokeDashoffset: 0, opacity: 1, offset: q.t1 },
        { strokeDasharray: '1 1', strokeDashoffset: 0, opacity: 1, offset: 1 }]
      : [{ opacity: 0, offset: 0 }, { opacity: 0, offset: q.t0, easing: E }, { opacity: 1, offset: q.t1 }, { opacity: 1, offset: 1 }];
    this._icoAn[k].push(p.animate(kf, { duration: A.ms, delay: delay || 0, fill: 'backwards' })); });
  return this._icoAn[k].length; }
_introQ(k) { const st = this.state || {}; if (this._introDone || !st.entered) return;
  const ks = (this._flowKeys || []).map((x) => x[0]), i = ks.indexOf(k); if (i < 0) return;
  this._introSeen = this._introSeen || {}; if (this._introSeen[k]) return; this._introSeen[k] = true;
  this._icoPlay(k, 250 + 220 * i);
  if (ks.every((x) => this._introSeen[x])) this._introDone = true; }
_keyOff() { if (this._onKey && typeof window !== 'undefined' && window.removeEventListener) window.removeEventListener('keydown', this._onKey); this._onKey = null; }
// the settings menu (D-232, V1): refs of the gear and of the menu; while the menu is open, Escape closes it (the focus back
// on the gear) and the arrow keys move between its items; on opening, the focus goes to the menu's checked layer
_gearFn() { if (!this._gearF) this._gearF = (el) => { this._gearEl = el; }; return this._gearF; }
_menuFn() { if (!this._menuF) this._menuF = (el) => { this._menuEl = el; }; return this._menuF; }
// the two drop-down menus of the top bar share this behaviour (V1; D-236 V6.1 for the workflows' menu): while one is open,
// Escape closes it (the focus back on its control) and the arrow keys move between its items; on opening, the focus goes
// to its checked item
_wfBtnFn() { if (!this._wfBtnF) this._wfBtnF = (el) => { this._wfBtnEl = el; }; return this._wfBtnF; }
_wfMenuFn() { if (!this._wfMenuF) this._wfMenuF = (el) => { this._wfMenuEl = el; this._kbPlace(el, 'wf'); }; return this._wfMenuF; }
_siBtnFn() { if (!this._siBtnF) this._siBtnF = (el) => { this._siBtnEl = el; }; return this._siBtnF; }
_siPanelFn() { if (!this._siPanelF) this._siPanelF = (el) => { this._siPanelEl = el; }; return this._siPanelF; }
_pjBtnFn() { if (!this._pjBtnF) this._pjBtnF = (el) => { this._pjBtnEl = el; }; return this._pjBtnF; }
_pjMenuFn() { if (!this._pjMenuF) this._pjMenuF = (el) => { this._pjMenuEl = el; this._kbPlace(el, 'pj'); }; return this._pjMenuF; }
// V19: in the kit look a menu opens under its button in the kit's bar, left-aligned with it, inside the window
_kbPlace(el, k) { const b = this._kb && this._kb[k]; if (!el || !b || !b.getBoundingClientRect || !el.offsetParent) return; const r = b.getBoundingClientRect(), o = el.offsetParent.getBoundingClientRect(),
  vw = (typeof window !== 'undefined' && window.innerWidth) || 1440, w = el.offsetWidth || 340; el.style.top = Math.round(r.bottom - o.top + 2) + 'px';
  el.style.left = Math.round(Math.max(8, Math.min(vw - w - 8, r.left)) - o.left) + 'px'; el.style.right = 'auto'; }
_dlgFn() { if (!this._dlgF) this._dlgF = (el) => { this._dlgEl = el; }; return this._dlgF; }
// the dialogs (D-242, V16.5b, c): over a scrim, the focus trapped inside (Tab and Shift+Tab cycle through its controls),
// Escape closes, the focus back on the project control
_dlgKey(ev) { const k = ev && ev.key, el = this._dlgEl;
  if (k === 'Escape') { if (ev.preventDefault) ev.preventDefault(); this._dlgClose(); return; }
  if (k === 'Tab' && el && el.querySelectorAll) { const doc = typeof document !== 'undefined' ? document : null;
    const items = Array.prototype.slice.call(el.querySelectorAll('button, input, a[href], [tabindex="0"]')).filter((x) => !x.disabled && x.getAttribute('aria-hidden') !== 'true');
    if (!items.length) return; const i = doc ? items.indexOf(doc.activeElement) : -1, n = items.length;
    const j = ev.shiftKey ? (i <= 0 ? n - 1 : i - 1) : (i < 0 || i >= n - 1 ? 0 : i + 1);
    if (ev.preventDefault) ev.preventDefault(); if (items[j].focus) items[j].focus(); } }
_dlgClose() { this.setState({ dlg: null, nf: null, of: null, addSrc: null, srcErr: null, ren: null }); if (this._pjBtnEl && this._pjBtnEl.focus) this._pjBtnEl.focus(); }
_menuRefs(which) { return which === 'pj' ? [this._pjBtnEl, this._pjMenuEl, 'pjOpen'] : which === 'wf' ? [this._wfBtnEl, this._wfMenuEl, 'wfOpen'] : which === 'si' ? [this._siBtnEl, this._siPanelEl, 'siOpen'] : [this._gearEl, this._menuEl, 'setOpen']; }
_setKeys() {
const st = this.state || {}, which = st.dlg ? 'dlg-' + st.dlg + (st.nf && st.nf.fromFile != null ? '-file' : '') : st.setOpen ? 'set' : st.wfOpen ? 'wf' : st.siOpen ? 'si' : st.pjOpen ? 'pj' : null, has = typeof window !== 'undefined' && window.addEventListener;
if (this._onSetKey && which !== this._keyWhich) { if (window.removeEventListener) window.removeEventListener('keydown', this._onSetKey); this._onSetKey = null; this._keyWhich = null; }
if (which && /^dlg/.test(which) && !this._onSetKey && has) {
  this._keyWhich = which; this._onSetKey = (ev) => this._dlgKey(ev); window.addEventListener('keydown', this._onSetKey);
  const el = this._dlgEl; if (el && el.querySelector) { const f = el.querySelector('input') || el.querySelector('button'); if (f && f.focus) f.focus(); }
  return; }
if (which && !this._onSetKey && has) {
  const [btn, menu, key] = this._menuRefs(which);
  this._keyWhich = which;
  this._onSetKey = (ev) => { const k = ev && ev.key, [b2, m2] = this._menuRefs(which);
    if (k === 'Escape') { if (ev.preventDefault) ev.preventDefault(); this.setState({ [key]: false }); if (b2 && b2.focus) b2.focus(); return; }
    if ((k === 'ArrowDown' || k === 'ArrowUp') && m2 && m2.querySelectorAll) {
      const items = Array.prototype.slice.call(m2.querySelectorAll('button, a')), doc = typeof document !== 'undefined' ? document : null;
      if (!items.length) return; if (ev.preventDefault) ev.preventDefault();
      const i = doc ? items.indexOf(doc.activeElement) : -1, n = items.length, j = k === 'ArrowDown' ? (i + 1) % n : (i <= 0 ? n - 1 : i - 1);
      if (items[j].focus) items[j].focus(); } };
  window.addEventListener('keydown', this._onSetKey);
  if (menu && menu.querySelector) { const f = menu.querySelector('[aria-checked="true"]') || menu.querySelector('button'); if (f && f.focus) f.focus(); }
}
}
// the first page: the logo alone, played once; then the interface (the end of the loop, Skip, a key; Start under reduced motion)
// ---- D-249 (V18.10): THE OPENING on one background, in ONE piece (these methods and opening() in the markup). One clock
// (_seqS, seconds since the sequence began, or a pinned instant) drives the logo, the waves (their clock), the absorption
// of the logo's last form into the wave, the word's fade, the page's fade and the rack of focus; with Motion off or reduced
// motion the logo stands still and the module cross-fades in place of the flight and of the rack
_seqS() { if (this._seqPin != null) return this._seqPin; const now = Date.now(); if (this._seqOrigin == null) this._seqOrigin = now; return (now - this._seqOrigin) / 1000; }
_seqPoints() { const cv = this._lcv, bg = this._bgEl; if (!cv || !bg || !cv.getBoundingClientRect || !bg.getBoundingClientRect) return null;
  const r = cv.getBoundingClientRect(), b = bg.getBoundingClientRect(), S = r.width; if (!(S > 0)) return null;
  const D = this._lgD(), calm = this._lgCalm(), P = (Waves.palettes || {})[this._palNow || 'forest'] || {};
  const p = calm ? this._lgStill(D) : this._lgAt(D, SEQ.T_ABS), q = calm ? p : this._lgAt(D, SEQ.T_ABS + 0.05), f = S / 100, rr = S / 520 * 1.6, out = [];
  for (let i = 0; i < D.N; i++) { if (!(p.vis[i] > 0)) continue;
    out.push({ x: r.left - b.left + p.x[i] * f, y: r.top - b.top + p.y[i] * f, r: rr * D.r[i] * p.sz[i], color: p.m[i] >= 0.5 ? P.accent : P.ink,
      alpha: Math.max(D.o[i], p.tint[i] * 0.85) * p.vis[i], vx: (q.x[i] - p.x[i]) * f / 0.05, vy: (q.y[i] - p.y[i]) * f / 0.05 }); }
  return { pts: out, cx: r.left - b.left + S / 2, cy: r.top - b.top + S / 2, S }; }
// the background's sequence: the logo's region quiet (and under the word), the absorption, the sharp stage then the rack
_seqMount() { const h = this._bg; if (!h || !this._lcv || (this.state || {}).entered) return; const P = this._seqPoints(); if (!P) return;
  // D-280: the logo plays plain on the page's ground (the waves hidden, no quiet zone); its last form's points then
  // rearrange INTO the waves' pattern (the module's assembly), the rest of the pattern fading in around them
  // D-282 (the user chose D-281's second way): dots are emitted from the logo's points as they fly; only TRAVEL of them
  // travel (the module's default, 8000, an even subset of the wave), the rest of the wave comes in with the blur
  h.setQuiet([]); h.absorb(P.pts, { start: SEQ.T_ABS, assemble: 'source', travel: this._travelN || SEQ.TRAVEL });   // _travelN: set only by the screenshots (the range shown to the user)
  const pl = h.plan(); this._tPage = pl.end - SEQ.PAGE_LEAD; this._tDone = this._tPage + SEQ.PAGE_IN;
  const pal = (Waves.palettes || {})[this._palNow || 'forest'] || {}, f = Waves.focusFor(!pal.dark, (this._bgEl && this._bgEl.clientWidth) || 1440);
  h.setFocus({ blur: 0, veil: 0 }, 0, -1e9); h.setFocus(f, SEQ.FOCUS_MS, this._tPage); }
_seqStart() { this._seqOn = true; this._seqOrigin = null; this._lgStillDrawn = null; if (this._bg) this._bg.setTime(this._seqPin != null ? this._seqPin : null);
  if (typeof window !== 'undefined' && window.addEventListener && !this._onKey) { this._onKey = () => this._enter(); window.addEventListener('keydown', this._onKey); }
  this._seqMount(); this._seqLoop(); }
_seqLoop() { if (this._seqRaf || typeof requestAnimationFrame !== 'function') return;
  const tick = () => { this._seqRaf = null; if (!this._seqOn) return; this._seqFrame(); if (this._seqOn && !(typeof document !== 'undefined' && document.hidden)) this._seqRaf = requestAnimationFrame(tick); };
  this._seqTick = tick; this._seqRaf = requestAnimationFrame(tick);
  if (!this._seqVis && typeof document !== 'undefined' && document.addEventListener) { this._seqVis = () => { if (!document.hidden && this._seqOn && !this._seqRaf) this._seqRaf = requestAnimationFrame(this._seqTick); };
    document.addEventListener('visibilitychange', this._seqVis); } }
_seqStop() { this._seqOn = false; if (this._seqRaf && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(this._seqRaf); this._seqRaf = null;
  if (this._seqVis && typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('visibilitychange', this._seqVis); this._seqVis = null; }
// one frame of what the module does not draw: the logo until its points leave, the word, the page's fade
_seqFrame() { const s = this._seqS(), calm = this._lgCalm(), mj = (u) => { u = u < 0 ? 0 : u > 1 ? 1 : u; return u * u * u * (10 - 15 * u + 6 * u * u); };
  if (this._tPage == null) this._seqMount();
  const tPage = this._tPage != null ? this._tPage : SEQ.T_ABS + 3;
  if (this._lcv) { const show = s < SEQ.T_ABS; if (this._lcv.style) this._lcv.style.visibility = show ? 'visible' : 'hidden';
    if (show) { const n = Math.round((this._lcv.clientWidth || 520) * ((typeof window !== 'undefined' && window.devicePixelRatio) || 1)); if (this._lcv.width !== n) { this._lcv.width = n; this._lcv.height = n; }
      if (!calm || this._lgStillDrawn !== this._palNow) { this._lgDraw(this._lcv, calm ? 0 : s, calm); this._lgStillDrawn = calm ? this._palNow : null; } } }
  if (this._word && this._word.style) this._word.style.opacity = String(1 - mj((s - SEQ.T_ABS) / SEQ.WORD));
  if (s >= tPage) { const u = Math.round(10 * mj((s - tPage) / SEQ.PAGE_IN)) / 10, st = this.state || {};
    if (u >= 1) { this._enter(); return; }
    if (!st.seqPage || st.pageU !== u) this.setState({ seqPage: true, pageU: u }); } }
// the page in use: the opening's overlay goes; the waves stay, blurred, on the same clock. Skip and a key end the sequence at once
_enter() { const st = this.state || {}; if (!st.entered && this._seqPin == null) { const end = (this._tDone || SEQ.T_ABS + 4) + 0.05; this._seqOrigin = Date.now() - end * 1000; }
  this._seqStop(); this._keyOff(); this.setState({ entered: true, seqPage: true, pageU: 1 }); }
_setLogoFn() { if (!this._setLogo) this._setLogo = (el) => { if (el === this._lcv) return; this._lcv = el || null; if (el && !(this.state || {}).entered) this._seqStart(); else if (!el) this._seqStop(); };
  return this._setLogo; }
_setWordFn() { if (!this._setWordF) this._setWordF = (el) => { this._word = el || null; }; return this._setWordF; }
// a still picture of the opening at instant t (screenshots and checks): the one clock pinned, the frame drawn
_pinOpening(t) { this._seqPin = t; if (this._bg) this._bg.setTime(t); this._lgStillDrawn = null; if (t < (this._tDone || 99)) { this.setState({ entered: false }); } this._seqFrame(); return this._seqS(); }
_replay() { this._seqStop(); this._seqOrigin = null; this._tPage = null; this._tDone = null; this._lcv = null; if (this._bg) this._bg.setTime(this._seqPin != null ? this._seqPin : null);
  this.setState({ entered: false, seqPage: false, pageU: 0, setOpen: false, tour: null }); }
renderVals() {
if (!this._sp) this._init();
this._tourMaps();
const s = this.state || {};
const T = this._T, sp = this._sp, member = this._member;
// the palette last chosen in Settings is remembered (browser storage, one key) and used from the first frame, the opening's included
const pal = s.pal || this._palStored() || this.props.palette || '__PAL__';
this._palNow = pal;
if (s.pal && s.pal !== this._palSaved) { this._palSaved = s.pal; try { const ls = typeof localStorage !== 'undefined' ? localStorage : null; if (ls) ls.setItem(PAL_KEY, s.pal); } catch (e) { /* no storage: nothing kept */ } }
const v0 = s.v0 == null ? 0 : s.v0, v1 = s.v1 == null ? T : s.v1, vw = v1 - v0;
const hasSel = s.a != null && s.b != null && Math.abs(s.b - s.a) >= 0.3;
const s0 = hasSel ? Math.min(s.a, s.b) : 0, s1 = hasSel ? Math.max(s.a, s.b) : T;
const t = s.t == null ? 0 : s.t;
const stat = s.stat || 'rate';
const sel = s.sel == null ? 21 : s.sel, excl = s.excl || [];
const f1 = (x) => (Math.round(x * 10) / 10).toFixed(1);

// the statistic of each electrode over the chosen span (or at the cursor, for "Live")
const vals = sp.map((a) => stat === 'rate' ? this._count(a, s0, s1) / (s1 - s0)
  : stat === 'cv' ? this._cv(a, s0, s1) : this._count(a, t - 0.3, t + 0.001));
let vmax = 0; vals.forEach((v) => { if (v === v && v > vmax) vmax = v; });
if (stat === 'live') vmax = Math.max(vmax, 3);
const unit = stat === 'rate' ? 'Hz' : stat === 'cv' ? '' : 'spikes';
const electrodes = sp.map((a, e) => {
  const v = vals[e], ok = v === v;
  const o = ok && vmax > 0 ? Math.max(0, Math.min(1, v / vmax)) : 0;
  return { id: e + 1, o: a.length ? (0.08 + 0.92 * o).toFixed(3) : '0',
    s: stat === 'live' ? (0.55 + 0.45 * o).toFixed(3) : '1',
    border: e === sel ? '2px solid var(--ink)' : excl.indexOf(e) >= 0 ? '1px dashed var(--flag)' : member[e] >= 0 ? '1px solid var(--mark)' : '1px solid var(--line)',
    text: (excl.indexOf(e) >= 0 ? 'excluded, ' : '') + (!a.length ? 'no spike' : !ok ? 'too few spikes' : f1(v) + (unit ? ' ' + unit : '')),
    pick: () => this.setState({ sel: e }) };
});
const stats = [['rate', 'Rate'], ['cv', 'Regularity'], ['live', 'Live']].map((p) => ({
  label: p[1], weight: p[0] === stat ? 600 : 400, color: p[0] === stat ? 'var(--on-accent)' : 'var(--muted)',
  pick: () => this.setState({ stat: p[0] }) }));
const thumbX = stat === 'rate' ? 0 : stat === 'cv' ? 100 : 200;
const legendTitle = stat === 'rate' ? 'Firing rate' : stat === 'cv' ? 'CV of inter-spike intervals' : 'Spikes in the last 0.3 s';
const legendMax = f1(vmax) + (unit ? ' ' + unit : '');

// the selected electrode
const a = sp[sel];
const selN = this._count(a, s0, s1), selCv = this._cv(a, s0, s1);
const selText = !a.length ? 'no spike recorded' : f1(selN / (s1 - s0)) + ' Hz · ' + selN + ' spikes'
  + (selCv === selCv ? ' · CV ' + f1(selCv) : '') + (member[sel] >= 0 ? ' · subregion ' + (member[sel] + 1) : '');
const lo = this._lb(a, v0 * 100), hi = this._lb(a, v1 * 100);
const train = [];
for (let i = lo; i < hi && train.length < 500; i++) train.push({ l: (100 * (a[i] / 100 - v0) / vw).toFixed(2) });
const NB = 60, counts = [];
let cmax = 1;
for (let b = 0; b < NB; b++) { const c = this._count(a, v0 + b * vw / NB, v0 + (b + 1) * vw / NB); counts.push(c); if (c > cmax) cmax = c; }
const bars = counts.map((c) => ({ h: (100 * c / cmax).toFixed(1) }));

// the time axis of the visible window
const steps = [0.5, 1, 2, 5, 10, 20];
let step = 20; for (let i = 0; i < steps.length; i++) { if (vw / steps[i] <= 7) { step = steps[i]; break; } }
const ticks = [];
for (let x = Math.ceil(v0 / step) * step; x <= v1 + 1e-9; x += step) { const lf = 100 * (x - v0) / vw;   // the end labels stay inside the axis (the audit of D-232's screenshots)
  ticks.push({ left: lf.toFixed(2), tx: lf < 3 ? '0%' : lf > 97 ? '-100%' : '-50%', label: (step < 1 ? f1(x) : Math.round(x)) + ' s' }); }

// the raster's interactions
const timeAt = (ev) => { const r = ev.currentTarget.getBoundingClientRect();
  const f = Math.min(1, Math.max(0, (ev.clientX - r.left) / Math.max(1, r.width))); return v0 + f * vw; };
const down = (ev) => { const x = timeAt(ev); this._drag = true; this._prev = { a: s.a, b: s.b }; this.setState({ a: x, b: x }); };
const move = (ev) => { if (this._drag) this.setState({ b: timeAt(ev) }); };
const up = (ev) => { if (!this._drag) return; this._drag = false; const x = timeAt(ev); const st = this.state || {};
  if (Math.abs(x - st.a) < 0.3) { const p = this._prev || {}; this.setState({ a: p.a == null ? null : p.a, b: p.b == null ? null : p.b, t: x }); }
  else this.setState({ b: x }); };
const leave = () => { if (this._drag) { this._drag = false; } };
const zoom = (k) => () => { const c = hasSel ? (s0 + s1) / 2 : (v0 + v1) / 2; const w = Math.min(T, Math.max(2, vw * k));
  const n0 = Math.max(0, Math.min(T - w, c - w / 2)); this.setState({ v0: n0, v1: n0 + w }); };
const zoomSel = () => { if (hasSel) { const w = Math.max(1, s1 - s0); const n0 = Math.max(0, Math.min(T - w, s0)); this.setState({ v0: n0, v1: n0 + w }); } };
const fit = () => this.setState({ v0: 0, v1: T });
const speeds = [0.25, 0.5, 1, 2, 4];
const si = s.si == null ? 2 : s.si;
const slower = () => this.setState({ si: Math.max(0, si - 1) });
const faster = () => this.setState({ si: Math.min(speeds.length - 1, si + 1) });
const togglePlay = () => {
  if (this._timer) { clearInterval(this._timer); this._timer = null; this.setState({ playing: false }); return; }
  if ((this.state || {}).motion === false) return;   // Motion off in the settings (D-232): nothing moves, playback included
  this._timer = setInterval(() => { const st = this.state || {};
    const on = st.a != null && st.b != null && Math.abs(st.b - st.a) >= 0.3;
    const p0 = on ? Math.min(st.a, st.b) : 0, p1 = on ? Math.max(st.a, st.b) : this._T;
    let nt = (st.t == null ? p0 : st.t) + 0.06 * speeds[st.si == null ? 2 : st.si]; if (nt > p1 || nt < p0) nt = p0; this.setState({ t: nt }); }, 60);
  this.setState({ playing: true, stat: 'live' }); };

const names = { forest: 'Forest', teal: 'Teal', rose: 'Rose', olive: 'Olive' };
const tok = __TOKENS__;
const palettes = Object.keys(names).map((k) => ({ label: names[k], bg: 'linear-gradient(90deg, ' + tok[k][0] + ' 50%, ' + tok[k][1] + ' 50%)',
  ring: k === pal ? '0 0 0 2px var(--ground), 0 0 0 3px var(--ink)' : '0 0 0 1px var(--line)', pick: () => this.setState({ pal: k }) }));
const layer = s.layer || this.props.layer || 'guided';
// the data the screens show: the illustrative example (every name and number a placeholder) or the synthetic
// tutorial data, whose values are the synthetic project's (gen3.py synth_source, from synth.json, synth_rec_eval.json
// and bench_burst_provider.py); what the synthetic project has no counterpart for stays illustrative and is labelled
const syn = s.src === 'synth', SY = SYNTH, arm = (k) => NAMES.arms[k] || k;   // every arm shown: its display name (names.json)
// the recordings of the folder: one selected at a time (the synthetic project's cohorts stand in for recordings)
const DEMO_RECS = EXAMPLE.recordingsOfFirst;
const recNames = syn ? SY.cohorts.map((q) => 'cohort ' + q.name + ' (' + q.gap + ')') : DEMO_RECS;
const recSel = Math.min(s.recSel || 0, recNames.length - 1), coh = SY.cohorts[syn ? recSel : 0];
const nfmt = (x) => String(x).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
const SRC = syn ? {
  label: SY.label, model: arm(SY.model.arm) + ' ensemble of ' + SY.members + ' networks, searched with cohort ' + SY.model.cohort,
  rec: 'cohort ' + coh.name + ' (' + coh.gap + '): ' + coh.wells + ' wells, ' + coh.windows + ' windows',
  recTitle: 'Cohort ' + coh.name + ', read as a recording',
  bin: SY.bin_ms + ' ms (1 / ' + SY.fs + ' Hz)', smooth: SY.smooth_ms + ' ms (Gaussian sd)', win: SY.T_win + ' s (' + nfmt(SY.W) + ' bins)',
  binS: '' + SY.bin_ms / 1000, smoothS: '' + SY.smooth_ms / 1000, ne: 'none: ' + SY.neurons + ' neurons pooled', nsub: 'one trace per well', thr: 'none',
  draws: '' + SY.n_post, seed: '' + SY.seed, batch: '' + SY.batch_rows,
  modelTitle: 'Synthetic bursts, arm ' + arm(SY.model.arm),
  modelQ: 'A test with known answers: do the networks recover the ' + SY.p + ' burst parameters of simulated wells, whose true values are recorded?',
  infers: SY.params.map((q) => q[0] + (q[1] ? ' [' + q[1] + ']' : '')).join(' · '),
  trained: nfmt(SY.sim_windows) + ' windows of the bench burst generator (' + nfmt(SY.sim_theta) + ' parameter vectors drawn uniformly on the box, '
    + SY.wells_per_donor + ' wells each, one window per well) · ' + SY.members + ' networks · arm ' + arm(SY.model.arm),
  reads: 'one trace per well: ' + SY.neurons + ' simulated neurons pooled, ' + SY.bin_ms + '-ms bins, smoothing sd ' + SY.smooth_ms + ' ms, windows of '
    + SY.T_win + ' s (' + nfmt(SY.W) + ' bins)',
  authors: 'not part of the synthetic project',
  fileName: 'synthetic ' + arm(SY.model.arm) + ' ensemble (illustrative name)', sha: 'illustrative',
  binsSmooth: SY.bin_ms / 1000 + ' s, ' + SY.smooth_ms / 1000 + ' s', drawsSeed: SY.n_post + ', ' + SY.seed,
  sumRec: 'cohort ' + coh.name + ' (' + coh.gap + ') · ' + coh.donors + ' donors · ' + coh.wells + ' wells', sumExcl: 'no counterpart (no electrodes)',
  sumReg: 'no counterpart: one pooled trace per well', cfgPath: 'projects/synth/synth.json', ens: arm(SY.model.arm) + ' · ' + SY.members + ' networks',
  cardTitle: 'Synthetic bursts, arm ' + arm(SY.model.arm), flagOf: 'of ' + coh.windows, flagN: '5',
} : {
  label: 'Example', model: 'Cortical culture', rec: DEMO_RECS[recSel], recTitle: DEMO_RECS[recSel].replace('.h5', ''),
  bin: '10 ms', smooth: '50 ms', win: '2.56 s (256 bins)', binS: '0.01', smoothS: '0.05', ne: '9', nsub: '4', thr: '0.1',
  draws: '1000', seed: '4242', batch: '256',
  modelTitle: 'Cortical culture, 9-electrode subregions', modelQ: 'Which synaptic parameters explain the bursting of mature cortical cultures?',
  infers: 'Excitatory strength [nS] · inhibitory strength [nS] · connection probability · background rate [Hz]',
  trained: 'simulated spiking networks, 5 neural networks, arm ' + arm('A2'), reads: '4 regions of 9 electrodes, 10-ms bins, windows of 2.56 s',
  authors: 'to fill · CC BY 4.0', fileName: 'cortical_9el_v2', sha: '9f2c41d0…c8d9e0f', binsSmooth: '0.01 s, 0.05 s', drawsSeed: '1000, 4242',
  sumRec: DEMO_RECS[recSel] + ' · 64 electrodes', sumExcl: 'none', sumReg: '4 of 9 electrodes', cfgPath: 'projects/cortical/cortical.json',
  ens: arm('A2') + ' · 5 networks', cardTitle: 'Cortical culture, 9-electrode subregions', flagOf: 'of 48', flagN: '5',
};
const dSyn = syn ? 'block' : 'none', dDemo = syn ? 'none' : 'block';
const stage = s.stage || 'flow';
const ICON = __ICONS__, PREV = __PREV__;
// the steps (D-232): Recording, Regions and Preprocessing of real data are ONE step, Processing, which opens the Processing
// layout; there is no Load step (the folders and files are named where they are used: the recordings in Processing, the
// simulations in Simulation, the model file in Model, the project file in its own panel)
const ALL = [['proc', 'Processing', 'Recording, regions, preprocessing'], ['sim', 'Simulation', 'The simulated data the model learns from'],
  ['arch', 'Architecture', 'The two networks, the search and the training'],
  ['run', 'Run', 'Where the search and the training run'],
  // D-238 (V9): Model, Inference and Posterior give way to ONE step, Results, whose three substeps open three layouts
  ['results', 'Results', 'Diagnostics, posteriors, embeddings'], ['summary', 'Summary', 'Everything on one page']];
// the workflows (D-194; D-232: "Infer from a recording" and "Preprocess and infer" are one)
const WF = [['infer', 'Infer from a recording', ['proc', 'results', 'summary']],
  // D-236 / D-238 (V6.4 corrected): no Optimisation and no Training step: both are the architecture step's
  ['full', 'Full pipeline, with training', ['proc', 'sim', 'arch', 'run', 'results', 'summary']],
  ['diag', 'Diagnose a model', ['arch', 'results', 'summary']],
  ['prepro', 'Process a recording', ['proc']]];
const wf = WF.some((w) => w[0] === s.wf) ? s.wf : 'infer';
const wfDef = WF.filter((w) => w[0] === wf)[0];
const stageDefs = ALL.filter((q) => wfDef[2].indexOf(q[0]) >= 0);
const inStage = { proc: ['proc'], arch: ['arch'], sim: ['job'], run: ['route'], results: ['results'], summary: ['summary'] };
const adds = {};
// what each step's layout may hold
const AVAIL = { proc: ['proc'], arch: ['arch'], sim: ['job'], run: ['route', 'job'], results: ['results'], summary: ['summary'] };
const PNAME = { proc: 'Processing', results: 'Results', summary: 'Summary', job: 'Progress of the job', arch: 'Model builder', route: 'Route and steps' };
const big = stage === 'flow' || !stageDefs.some((q) => q[0] === stage);
const lay = s.lay || {};
const layoutOf = (st) => lay[st] || (inStage[st] || []).concat(((adds[layer] || {})[st]) || []);
const cur = big ? [] : layoutOf(stage);
const shown = (k) => cur.indexOf(k) >= 0;
const pos = (k) => { const i = cur.indexOf(k); return i < 0 ? 99 : i; };
const idx = stageDefs.findIndex((q) => q[0] === stage);
const go = (k) => () => this.setState({ stage: k, cfg: false, info: null, siOpen: false, seen: Object.assign({}, (this.state || {}).seen || {}, { [k]: true }) });
// the flowchart's nodes (with each step's state) are built further down, once the states are known (flowNodes)
// the workflows are chosen in the workflows' menu of the top bar (D-236, V6.1)
const workflows = WF.map((w) => ({ label: w[1], count: w[2].length + (w[2].length === 1 ? ' step' : ' steps'), weight: w[0] === wf ? 600 : 400,
  mark: w[0] === wf ? 'var(--accent)' : 'transparent', current: w[0] === wf ? 'true' : 'false', tour: 'wf-' + w[0],
  border: w[0] === wf ? '2px solid var(--accent)' : '2px solid transparent', color: w[0] === wf ? 'var(--ink)' : 'var(--muted)',
  pick: () => { this.setState({ wf: w[0], stage: 'flow', cfg: false, info: null, hov: null, wfOpen: false }); if (this._wfBtnEl && this._wfBtnEl.focus) this._wfBtnEl.focus(); } }));

// the layout window (D-194): every step of the workflow, what it shows and in which order
const ls = stageDefs.some((q) => q[0] === s.layStage) ? s.layStage : stageDefs[0][0];
const lcur = layoutOf(ls);
const setLay = (arr) => { const o = Object.assign({}, (this.state || {}).lay || {}); o[ls] = arr; this.setState({ lay: o, dragKey: null }); };
const place = (k, before) => { const a = lcur.filter((x) => x !== k); const i = before == null ? a.length : Math.max(0, a.indexOf(before));
  a.splice(before == null || a.indexOf(before) < 0 ? a.length : i, 0, k); setLay(a); };
const allow = (ev) => { ev.preventDefault(); };
const laySteps = stageDefs.map((q) => ({ label: q[1], icon: ICON[q[0]], count: layoutOf(q[0]).length, weight: q[0] === ls ? 600 : 400,
  bg: q[0] === ls ? 'var(--surface)' : 'transparent', mark: q[0] === ls ? 'var(--accent)' : 'var(--line)', custom: lay[q[0]] ? 'yours' : 'preset',
  pick: () => this.setState({ layStage: q[0] }) }));
const layPlaced = lcur.map((k, i) => ({ label: PNAME[k], prev: PREV[k], num: i + 1, o: s.dragKey === k ? 0.35 : 1,
  start: (ev) => { this._dragKey = k; if (ev && ev.dataTransfer) { try { ev.dataTransfer.setData('text/plain', k); } catch (e) {} } this.setState({ dragKey: k }); },
  end: () => { this._dragKey = null; this.setState({ dragKey: null }); },
  drop: (ev) => { ev.preventDefault(); ev.stopPropagation(); const d = this._dragKey; this._dragKey = null; if (d && d !== k) place(d, k); else this.setState({ dragKey: null }); },
  remove: () => setLay(lcur.filter((x) => x !== k)),
  up: () => { if (i > 0) { const a = lcur.slice(); a[i] = a[i - 1]; a[i - 1] = k; setLay(a); } }, upO: i > 0 ? 1 : 0.25 }));
const layPalette = (AVAIL[ls] || []).map((k) => { const inn = lcur.indexOf(k) >= 0; return { label: PNAME[k], prev: PREV[k], o: inn ? 0.4 : 1,
  note: inn ? 'in the layout' : 'drag, or click to add', pressed: inn ? 'true' : 'false',
  start: (ev) => { this._dragKey = k; if (ev && ev.dataTransfer) { try { ev.dataTransfer.setData('text/plain', k); } catch (e) {} } this.setState({ dragKey: k }); },
  end: () => { this._dragKey = null; this.setState({ dragKey: null }); },
  pick: () => { if (inn) setLay(lcur.filter((x) => x !== k)); else place(k, null); } }; });
const dropZone = (ev) => { ev.preventDefault(); const d = this._dragKey; this._dragKey = null; if (d) place(d, null); };
const layOpen = !!s.layoutOpen;
const jobText = (syn ? { sim: 'The simulated arm of the synthetic project: ' + nfmt(SY.sim_theta) + ' parameter vectors drawn uniformly on the box, '
    + SY.wells_per_donor + ' wells each, one window of ' + SY.T_win + ' s per well: ' + nfmt(SY.sim_windows) + ' windows.',
  search: SY.trials + ' trials per search (' + SY.n_initial + ' initial points, then ' + SY.gp_rounds + ' rounds of ' + SY.per_round + '); '
    + SY.searches.length + ' searches: ' + SY.searches.map((q) => arm(q.arm) + ' with cohort ' + q.cohort).join(', ') + '.',
  train: 'The best trial of each search refitted as an ensemble of ' + SY.members + ' networks, one seed each.' }
  : { sim: 'Simulations of the model across its parameter ranges.', search: 'Trials of the hyper-parameter search.',
  train: 'The final networks, one curve each.' })[stage] || '';
// the values the job steps state, each with its explanation (the simulated arm's counts have no id: see the report)
const jobEx = (({ sim: [['Window length', 'window_bins']], search: [['Initial points', 'n_initial_points'], ['Rounds', 'gp_rounds'], ['Trials per round', 'trials_per_round']],
  train: [['Networks', 'members']] })[stage] || []).map((q) => ({ label: q[0], id: q[1], ex: this._ex(q[1]), aria: 'Explain: ' + this._plain(q[0]) }));
const layers = [['guided', 'Guided', 'the essentials'], ['standard', 'Standard', 'each window'], ['expert', 'Expert', 'every number'], ['author', 'Author', 'building a model']].map((l) => ({
  desc: l[2], mark: l[0] === layer ? 'var(--accent)' : 'transparent', pressed: l[0] === layer ? 'true' : 'false',
  label: l[1], weight: l[0] === layer ? 600 : 400, color: l[0] === layer ? 'var(--ink)' : 'var(--muted)',
  border: l[0] === layer ? '2px solid var(--accent)' : '2px solid transparent', current: l[0] === layer ? 'page' : 'false',
  chk: l[0] === layer ? 1 : 0, pick: () => this.setState({ layer: l[0], lay: {} }) }));
const stepUi = big ? 'none' : 'flex';
const d = (k, v) => shown(k) ? v : 'none';
const nWin = syn ? coh.windows : Math.floor((s1 - s0) / 2.56) * 4;

// what the workflow works from (D-195, D-206): the data are FOLDERS, named by the user and listed by the tool, never
// loaded whole; a model file is one bundle; a project file is optional (without one, each step writes its part). Since
// D-232 there is no Load step: each is named in the step that uses it (the recordings in Processing, the simulations in
// Simulation, the model file in Model) and the project file in its own panel
const LOADS = { model: ['Model file', 'a .sbibundle: the trained networks, their card and their checks', 'file', 'model_file'],
  sims: ['Folder of the simulations', 'the simulator’s runs: the tool lists them and reads them on demand', 'folder', 'data_folder_simulations'],
  recs: ['Folder of the recordings', 'the recordings: the tool lists them, and you select one at a time', 'folder', 'data_folder_recordings'] };
const loadKeys = { infer: ['model', 'recs'], full: ['sims', 'recs'], diag: ['model'], prepro: ['recs'] }[wf];
// the example project (illustrative): the model file is chosen unless the user takes it back; the recordings and the
// simulations are the source lists below (D-242, V16.3)
const loaded0 = s.loaded || { model: true }, pfile = !!s.pfile;
// ---- D-242 (V16.5): projects. A project is a NAME and a FOLDER, <path>/<name>/, which holds every file the tool generates
// on this computer; the sources are read where they are and never copied. The example has a project open and two recent
// ones. Every path is an example path; FS is the frame's illustrative picture of the computer's folders (in the
// application the tool's server lists them): 'project' holds a project.json, 'files' is a folder that is not empty,
// 'empty' an empty one
const PJ_PARENT = EXAMPLE.project.parent, PJ0 = { name: syn ? SY.dataset : EXAMPLE.project.name, parent: PJ_PARENT };
const FS = EXAMPLE.folders;
const fsOf = (dir) => { const o = Object.assign({}, FS[dir] || {}); if (dir === PJ_PARENT) o[PJ0.name] = 'project'; return o; };
const PJ_PICK = Object.keys(EXAMPLE.folders);   // the dialogs' folder list (illustrative)
const proj = s.proj === undefined ? PJ0 : s.proj, RECENT0 = EXAMPLE.recent;
const recent = (s.recent || RECENT0).filter((q) => !proj || q.name !== proj.name || q.parent !== proj.parent);
const pjDir = (q) => q ? q.parent.replace(/\/+$/, '') + '/' + q.name : '';
const projDir = pjDir(proj), noProj = !proj;
const kindAt = (path) => { const x = String(path || '').replace(/\/+$/, ''), i = x.lastIndexOf('/'); return i > 0 ? (fsOf(x.slice(0, i))[x.slice(i + 1)] || null) : null; };
// a folder's name (a project's, a label, an export set's): what the tool refuses, naming the field
const badName = (n, what) => { n = String(n == null ? '' : n); return !n.trim() ? what + ': empty' : n !== n.trim() ? what + ': no space at either end'
  : /[\/\\:*?"<>|]/.test(n) ? what + ': not a valid folder name (no / \\ : * ? " < > |)' : n === '.' || n === '..' ? what + ': not a valid folder name' : n.length > 64 ? what + ': at most 64 characters' : ''; };
const badPath = (x, what) => { x = String(x == null ? '' : x).trim(); return !x ? what + ': empty' : !/^(\/|~\/|[A-Za-z]:\\)/.test(x) ? what + ': not an absolute path' : ''; };
// ---- D-242 (V16.3): the sources. Where recordings are loaded (Processing) and where simulations are (Simulation) the user
// builds a LIST of sources: a folder (or a file), a LABEL unique in the project (default: the folder's name), what was found
// in it. All are processed with the same settings: there is no per-source setting. The label names the batch everywhere
// after. Keys proposed: data.recordings[] = {label, path}, data.simulations[] = {label, path}
const FOUND = {};
if (!syn) { EXAMPLE.batches.concat(EXAMPLE.moreBatches).forEach((q) => { FOUND[q.path] = [q.recordings, q.cultures, q.format]; });
  EXAMPLE.banks.concat(EXAMPLE.moreBanks).forEach((q) => { FOUND[q.path] = [q.campaigns, 'campaigns', '.npz shards']; }); }
if (syn) { SY.cohorts.forEach((q) => { FOUND['<banks folder>/' + SY.dataset + '_real_' + q.name] = [q.windows, 'windows', 'one .npz shard']; });
  FOUND['<banks folder>/' + SY.dataset + '_sim'] = [SY.shards, 'shards', '.npz, ' + nfmt(SY.sim_windows) + ' windows']; }
const SRC0 = syn ? { recs: SY.cohorts.map((q) => ({ label: q.name, path: '<banks folder>/' + SY.dataset + '_real_' + q.name })),
    sims: [{ label: 'S', path: '<banks folder>/' + SY.dataset + '_sim' }] }
  : { recs: EXAMPLE.batches.map((q) => ({ label: q.label, path: q.path })), sims: EXAMPLE.banks.map((q) => ({ label: q.label, path: q.path })) };
const SRC_PICK = { recs: Object.keys(FOUND).filter((x) => syn ? /_real_/.test(x) : /^\/data\/recordings/.test(x)), sims: Object.keys(FOUND).filter((x) => syn ? /_sim$/.test(x) : /^\/data\/simulations/.test(x)) };
const SRCK = { recs: 'data.recordings[]', sims: 'data.simulations[]' };
const srcsNow = (st) => ({ recs: ((st.srcs || {}).recs) || SRC0.recs, sims: ((st.srcs || {}).sims) || SRC0.sims });
const srcs = srcsNow(s), loaded = Object.assign({}, loaded0, { recs: srcs.recs.length > 0, sims: srcs.sims.length > 0 });
// the lists are kept in two places: the project's (k = recs, sims) and the New project dialog's (k = nrecs, nsims)
const sOwn = (k) => k === 'recs' || k === 'sims' ? null : 'nf', sBase = (k) => sOwn(k) ? k.slice(1) : k;
const sList = (st, k) => sOwn(k) ? ((st.nf || {})[sBase(k)] || []) : srcsNow(st)[k];
const sSet = (k, arr, extra) => { const st = this.state || {};
  if (sOwn(k)) this.setState(Object.assign({ nf: Object.assign({}, st.nf || {}, { [sBase(k)]: arr }) }, extra || {}));
  else this.setState(Object.assign({ srcs: Object.assign({}, srcsNow(st), { [k]: arr }) }, extra || {})); };
// a label must be unique in the project: among the recordings' and the simulations' sources together
const sLabels = (st, k, except) => ['recs', 'sims'].map((b) => sOwn(k) ? 'n' + b : b).reduce((acc, kk) => acc.concat(sList(st, kk).filter((q, i) => !(kk === k && i === except)).map((q) => q.label.toLowerCase())), []);
const badLabel = (st, k, lab, except) => badName(lab, 'Label') || (sLabels(st, k, except).indexOf(String(lab).toLowerCase()) >= 0 ? 'Label: “' + lab + '” is already used in this project' : '');
const defLabel = (path) => { const x = String(path || '').replace(/\/+$/, ''); return x.slice(x.lastIndexOf('/') + 1); };
// the operations (each returns '' or the refusal, which the list shows)
const srcOps = {
  add: (k, path, label) => { const st = this.state || {}, e = badPath(path, 'Folder') && !/^<banks folder>/.test(String(path)) ? badPath(path, 'Folder') : badLabel(st, k, label, -1);
    if (e) { this.setState({ srcErr: { k, i: -1, msg: e } }); return e; }
    sSet(k, sList(st, k).concat([{ label: label, path: String(path).trim() }]), { addSrc: null, srcErr: null }); return ''; },
  rename: (k, i, label) => { const st = this.state || {}, a = sList(st, k).slice(); if (!a[i]) return 'none';
    if (label === a[i].label) { this.setState({ ren: null, srcErr: null }); return ''; }
    const e = badLabel(st, k, label, i); if (e) { this.setState({ ren: null, srcErr: { k, i, msg: e + ': refused, the label stays “' + a[i].label + '”' } }); return e; }
    a[i] = Object.assign({}, a[i], { label: label }); sSet(k, a, { ren: null, srcErr: null }); return ''; },
  move: (k, i, dd) => { const a = sList(this.state || {}, k).slice(), j = i + dd; if (j < 0 || j >= a.length) return 'none'; const x = a[i]; a[i] = a[j]; a[j] = x; sSet(k, a, { srcErr: null }); return ''; },
  remove: (k, i) => { const a = sList(this.state || {}, k).slice(); if (!a[i]) return 'none'; a.splice(i, 1); sSet(k, a, { srcErr: null, ren: null }); return ''; } };
this._srcOps = srcOps;
const foundOf = (path) => { const f = FOUND[path]; return f ? (syn ? f[0] + ' ' + f[1] + ' · ' + f[2] : typeof f[1] === 'number' ? f[0] + ' recordings · ' + f[1] + ' cultures · ' + f[2] : f[0] + ' ' + f[1] + ' · ' + f[2]) : 'not listed yet'; };
const srcView = (k) => { const a = sList(s, k), ren = s.ren && s.ren.k === k ? s.ren : null, err = s.srcErr && s.srcErr.k === k ? s.srcErr : null, add = s.addSrc && s.addSrc.k === k ? s.addSrc : null;
  const pick = SRC_PICK[sBase(k)];
  return { k, key: SRCK[sBase(k)], keyTour: 'key-' + k, exFn: k === 'recs' ? this._ex('data_folder_recordings') : k === 'sims' ? this._ex('data_folder_simulations') : null, tour: 'src-' + k, n: a.length, count: a.length + (a.length === 1 ? ' source' : ' sources'), empty: !a.length,
    rows: a.map((q, i) => { const known = !!FOUND[q.path];
      return { i, label: q.label, path: q.path, found: foundOf(q.path), known, stFill: known ? 'var(--st-done)' : 'var(--st-todo)', stWord: known ? 'listed' : 'not listed yet',
        labelV: ren && ren.i === i ? ren.v : q.label, tour: 'src-' + k + '-' + i, err: err && err.i === i ? err.msg : '', errOn: !!(err && err.i === i),
        aria: 'Label of the source ' + (i + 1) + ', ' + q.path,
        focus: () => { const st = this.state || {}; if (!(st.ren && st.ren.k === k && st.ren.i === i)) this.setState({ ren: { k, i, v: q.label }, srcErr: null }); },
        input: (ev) => this.setState({ ren: { k, i, v: ev && ev.target ? ev.target.value : '' } }),
        commit: () => { const st = this.state || {}; if (st.ren && st.ren.k === k && st.ren.i === i) srcOps.rename(k, i, st.ren.v); },
        key: (ev) => { const kk = ev && ev.key; if (kk === 'Enter') { if (ev.preventDefault) ev.preventDefault(); const st = this.state || {}; if (st.ren) srcOps.rename(k, i, st.ren.v); }
          else if (kk === 'Escape') { if (ev.stopPropagation) ev.stopPropagation(); this.setState({ ren: null }); } },
        up: () => srcOps.move(k, i, -1), down: () => srcOps.move(k, i, 1), remove: () => srcOps.remove(k, i),
        upDis: i === 0 ? 'true' : 'false', downDis: i === a.length - 1 ? 'true' : 'false', upO: i === 0 ? 0.35 : 1, downO: i === a.length - 1 ? 0.35 : 1 }; }),
    addOn: !!add, addOff: !add, addPath: add ? add.path : '', addLabel: add ? add.label : '', addErr: err && err.i === -1 ? err.msg : '', addErrOn: !!(err && err.i === -1),
    addFound: add && add.path ? foundOf(add.path.trim()) : '',
    openAdd: () => this.setState({ addSrc: { k, path: '', label: '', touched: false }, srcErr: null, ren: null }), cancelAdd: () => this.setState({ addSrc: null, srcErr: null }),
    addPathIn: (ev) => { const v = ev && ev.target ? ev.target.value : '', st = this.state || {}, ad = Object.assign({}, st.addSrc || { k }); ad.path = v; if (!ad.touched) ad.label = defLabel(v); this.setState({ addSrc: ad, srcErr: null }); },
    addLabelIn: (ev) => { const st = this.state || {}, ad = Object.assign({}, st.addSrc || { k }); ad.label = ev && ev.target ? ev.target.value : ''; ad.touched = true; this.setState({ addSrc: ad, srcErr: null }); },
    addGo: () => { const st = this.state || {}, ad = st.addSrc || {}; srcOps.add(k, ad.path || '', ad.label == null ? '' : ad.label); },
    addKey: (ev) => { if (ev && ev.key === 'Enter') { if (ev.preventDefault) ev.preventDefault(); const ad = (this.state || {}).addSrc || {}; srcOps.add(k, ad.path || '', ad.label || ''); } },
    picks: pick.map((x) => ({ path: x, name: defLabel(x), pick: () => { const st = this.state || {}, ad = Object.assign({}, st.addSrc || { k }); ad.path = x; if (!ad.touched) ad.label = defLabel(x); this.setState({ addSrc: ad, srcErr: null }); } })) }; };
const srcRecs = srcView('recs'), srcSims = srcView('sims');
// D-242 (V16.4): the Summary step's window. WHICH batches (all, or some by label), HOW they are shown (pooled, side by side
// by label, both), WHICH contents (one row per kind of result the project holds), and under "Save" one or more named export
// sets, each with its batches, contents, formats, the configuration and the project file or not, and its destination:
// exports/<set name>/ in the project's folder by default, or a path the user gives (the one case where the tool writes
// outside the project's folder, and it says so). A set shows the tree it will write before anything is saved.
const labelsR = srcs.recs.map((q) => q.label);
const KINDS = [['proc', 'Processing statistics', 'Processing'], ['diag', 'Network diagnostics', 'Results'], ['post', 'Posteriors', 'Results'], ['emb', 'Embeddings', 'Results'], ['cfg', 'Configuration', '']];
const FMT = { fig: [['png', 'PNG'], ['svg', 'SVG'], ['pdf', 'PDF']], tab: [['csv', 'CSV'], ['parquet', 'Parquet']], arr: [['npz', 'NPZ'], ['h5', 'HDF5']] };
const FMTN = { fig: 'Figures', tab: 'Tables', arr: 'Arrays' };
const sum = Object.assign({ batches: null, show: 'side', contents: { proc: true, diag: true, post: true, emb: true, cfg: true } }, s.sum || {});
const sumB = sum.batches == null ? labelsR : sum.batches.filter((l) => labelsR.indexOf(l) >= 0);
const setSum = (o) => this.setState({ sum: Object.assign({}, sum, (this.state || {}).sum || {}, o) });
const SET0 = [{ name: syn ? 'cohorts' : EXAMPLE.exportSet, batches: labelsR.slice(0, 2), contents: { proc: true, diag: false, post: true, emb: false, cfg: true },
  fmt: { fig: 'png', tab: 'csv', arr: 'npz' }, withCfg: true, withPf: true, dest: null }];
const sets = s.sets || SET0, setI = Math.min(s.setI == null ? 0 : s.setI, Math.max(0, sets.length - 1)), curSet = sets[setI] || null;
const setUpd = (i, o) => { const a = ((this.state || {}).sets || SET0).slice(); a[i] = Object.assign({}, a[i], o); this.setState({ sets: a, saved: null }); };
// what a set writes: a short tree, the labels as folders (results of one batch), then what belongs to the whole project
const treeOf = (q) => { if (!q) return []; const root = q.dest ? q.dest.replace(/\/+$/, '') + '/' : 'exports/' + q.name + '/', L = [], on = (kk) => !!q.contents[kk];
  const ff = FMT.fig.filter((x) => x[0] === q.fmt.fig)[0][1], ft = FMT.tab.filter((x) => x[0] === q.fmt.tab)[0][1], fa = FMT.arr.filter((x) => x[0] === q.fmt.arr)[0][1];
  const per = (lab) => { const rows = []; if (on('proc')) rows.push('processing/  statistics (' + ft + '), figures (' + ff + ')');
    if (on('post')) rows.push('posteriors/  summaries (' + ft + '), draws (' + fa + '), figures (' + ff + ')'); if (on('emb')) rows.push('embeddings/  coordinates (' + fa + '), figures (' + ff + ')'); return rows; };
  L.push({ t: (q.dest ? '' : projDir + '/') + root, d: 0 });
  const bl = q.batches.filter((l) => labelsR.indexOf(l) >= 0), pr = per('');
  if (pr.length && (sum.show === 'side' || sum.show === 'both')) bl.forEach((l) => { L.push({ t: l + '/', d: 1 }); pr.forEach((r) => L.push({ t: r, d: 2 })); });
  if (pr.length && (sum.show === 'pooled' || sum.show === 'both') && bl.length) { L.push({ t: 'pooled/  (' + bl.join(' + ') + ')', d: 1 }); pr.forEach((r) => L.push({ t: r, d: 2 })); }
  if (on('diag')) L.push({ t: 'diagnostics/  tables (' + ft + '), figures (' + ff + ')', d: 1 });
  if (q.withCfg) L.push({ t: 'config/  the configuration files', d: 1 });
  if (q.withPf) L.push({ t: 'project.json', d: 1 });
  return L.map((r) => ({ t: r.t, pad: (6 + 18 * r.d) + 'px', w: r.d === 0 ? 600 : 400 })); };
const setNameBad = (i, n) => badName(n, 'Name of the set') || (sets.some((q, j) => j !== i && q.name.toLowerCase() === String(n).toLowerCase()) ? 'Name of the set: “' + n + '” is already used' : '');
// the model file: one bundle, chosen where it is used (the Results step of a workflow that loads one)
const inWfK = (k) => wfDef[2].indexOf(k) >= 0;
const loadItem = (k) => { const L = LOADS[k], on = !!loaded[k];
  return { label: L[0], hint: L[1], kind: 'File', status: on ? EXAMPLE.model.file : 'click to choose the file',
    mark: on ? 'var(--accent)' : 'transparent', line: 'solid', listOn: false, list: [],
    exOn: true, ex: this._ex(L[3]), exAria: 'Explain: ' + this._plain(L[0]), tour: 'file-' + k, id: L[3], exLabel: 'What this file is',
    pressed: on ? 'true' : 'false',
    pick: () => { const o = Object.assign({}, (this.state || {}).loaded || { model: true }); o[k] = !o[k]; this.setState({ loaded: o }); } }; };
const fileModel = [loadItem('model')];
const dataSet = pfile || loadKeys.filter((k) => k !== 'model').every((k) => loaded[k]);

// the project file (D-206): ONE file describes the project; each step writes its part, and the panel shows it growing
const seen = s.seen || {}, modelWf = loadKeys.indexOf('model') >= 0, trainWf = wfDef[2].indexOf('run') >= 0;
const route = s.route || null;
const partOf = (k) => {
  if (pfile) return ['set', 'from your project file'];
  if (k === 'data') return dataSet ? ['set', loadKeys.filter((q) => q !== 'model').map((q) => q === 'recs' ? 'recordings: ' + srcs.recs.map((x) => x.label).join(', ') : 'simulations: ' + srcs.sims.map((x) => x.label).join(', ')).join(' \u00b7 ')]
    : ['open', wf === 'full' ? 'the Processing and Simulation steps' : 'the Processing step'];
  if (k === 'prep') return modelWf ? (loaded.model ? ['set', 'from the model file'] : ['open', 'comes with the model file'])
    : seen.proc ? ['set', 'the Processing step'] : ['open', 'the Processing step'];
  if (k === 'arch') return modelWf ? (loaded.model ? ['set', 'from the model file'] : ['open', 'comes with the model file'])
    : !trainWf ? ['none', 'not part of this workflow'] : seen.arch ? ['set', 'the Architecture step'] : ['open', 'the Architecture step'];
  if (k === 'train') return modelWf ? (loaded.model ? ['set', 'from the model file'] : ['open', 'comes with the model file'])
    : !trainWf ? ['none', 'not part of this workflow'] : seen.arch ? ['set', 'the Architecture step'] : ['open', 'the Architecture step'];
  return !trainWf ? ['none', 'nothing is trained in this workflow'] : route ? ['set', route === 'local' ? 'this computer' : 'the HPC'] : ['open', 'the Run step'];
};
const pfParts = [['data', 'Data'], ['prep', 'Preprocessing'], ['arch', 'Architecture and search'], ['train', 'Training'], ['runs', 'Where it runs']].map((q) => {
  const p = partOf(q[0]); return { label: q[1], state: p[0] === 'set' ? 'set' : p[0] === 'open' ? 'open' : 'not needed', from: p[1],
    mark: p[0] === 'set' ? 'var(--accent)' : 'transparent', o: p[0] === 'none' ? 0.55 : 1 }; });
const pfCount = pfParts.filter((q) => q.state === 'set').length + ' of ' + pfParts.filter((q) => q.state !== 'not needed').length + ' parts set';

// the Run step (D-206): two routes; three stages in a fixed order, each opened only by the one before
const lvlR = layer === 'guided' ? 0 : layer === 'standard' ? 1 : 2;
const RS = [['smoke', 'Smoke tests', 'run_stage_smoke'], ['dry', 'Dry runs', 'run_stage_dry'], ['full', 'The whole chain', 'run_stage_full']];
// what each stage is (today's code: the smoke tests are separate files; pipeline.py run --dry-run prints the plan and the refusals)
const RDESC = { smoke: 'the package’s smoke tests: separate files today, no single command yet', dry: 'prints the plan and the refusals; nothing is submitted or trained',
  full: 'builds the banks, runs the searches, fits the ensembles' };
const rsDone = s.rsDone || {}, rsRun = s.rsRun || null;
// the sub-steps each stage reports (the prototype simulates their progress: nothing runs). The dry run is pipeline.py's
// (_dry_run: the stage table, every submission with its command line and cores, every refusal; nothing submitted);
// the whole chain is the synthetic graph of stages/synthetic.py (sim_bank, real_bank_<r>, search_<q>, best_fit_<q>)
const RSUB = { smoke: [['Check the project file', 1], ['Run the smoke tests', 28], ['Report', 1]],
  dry: [['Read and check the project file', 1], ['The table of steps', 1], ['Every submission and its cores', 1], ['Every refusal', 1]],
  full: syn ? [['Simulated bank', SY.shards], ['The cohorts’ banks', SY.cohorts.length], ['Searches', SY.searches.length * SY.trials], ['Best fits', SY.searches.length * SY.members]]
    : [['Simulated bank', 12], ['The recordings’ bank', 1], ['Searches', 3 * 60], ['Best fits', 3 * 5]] };
const RSUNIT = { smoke: 'tests', dry: 'parts', full: 'jobs' };
const RDUR = { smoke: 4000, dry: 5000, full: 9000 };
const rsStart = (k) => () => { const st = this.state || {}, dn = st.rsDone || {}, i = RS.findIndex((q) => q[0] === k);
  if (st.rsRun || dn[k] || (i > 0 && !dn[RS[i - 1][0]])) return;
  const t0 = Date.now(); this.setState({ rsRun: { key: k, f: 0 } });
  this._rsT = setInterval(() => { const f = Math.min(1, (Date.now() - t0) / RDUR[k]);
    if (f >= 1) { clearInterval(this._rsT); this._rsT = null; const d2 = Object.assign({}, (this.state || {}).rsDone || {}); d2[k] = true; this.setState({ rsRun: null, rsDone: d2 }); }
    else this.setState({ rsRun: { key: k, f } }); }, 150); };
const rsItems = RS.map((q, i) => { const done = !!rsDone[q[0]], open = i === 0 || !!rsDone[RS[i - 1][0]], running = !!rsRun && rsRun.key === q[0];
  return { num: i + 1, label: q[1], id: q[2], desc: RDESC[q[0]], ex: this._ex(q[2]), exAria: 'Explain: ' + this._plain(q[1]), start: rsStart(q[0]), tour: 'rs-' + q[0],
    state: done ? STN.done : running ? STN.running : open ? STN.notrun : STN.blocked + ': waits for ' + RS[i - 1][1].toLowerCase(),
    // a finished stage: its button says Done and takes the quiet, inactive look of the cluster route's Done (not the primary Run)
    btn: done ? STN.done : running ? STN.running : 'Run', dis: done || running || !open || (!!rsRun && !running) ? 'true' : 'false',
    bBg: done ? 'transparent' : 'var(--accent)', bFg: done ? 'var(--muted)' : 'var(--on-accent)', bBd: done ? 'var(--line)' : 'var(--accent)', bCur: done ? 'default' : 'pointer', kCls: done ? 'kt-quiet' : 'kt-pri',
    o: open ? 1 : 0.5, mark: done ? 'var(--accent)' : 'transparent' }; });
let rpv = { on: false, text: '', eta: '', w: '0', stages: [], count: '', detail: '' };
if (rsRun) { const sub = RSUB[rsRun.key], f = rsRun.f, n = sub.length; let j = Math.min(n - 1, Math.floor(f * n)); const fin = f * n - j;
  const tot = sub[j][1], dn = Math.min(tot, Math.floor(fin * tot)), left = Math.max(1, Math.ceil((1 - f) * RDUR[rsRun.key] / 1000));
  rpv = { on: true, text: RS.filter((q) => q[0] === rsRun.key)[0][1] + ': ' + sub[j][0].toLowerCase(), eta: f < 0.05 ? 'estimating the time left' : 'about ' + left + ' s left',
    w: (100 * f).toFixed(1), stages: sub.map((q, i) => ({ label: (i + 1) + ' ' + q[0], weight: i === j ? 600 : 400, o: i > j ? 0.55 : 1 })),
    count: 'part ' + (j + 1) + ' of ' + n + ' · ' + dn + ' of ' + tot + ' ' + RSUNIT[rsRun.key],
    detail: '[' + rsRun.key + '] ' + sub.map((q, i) => q[0].toLowerCase() + ': ' + (i < j ? q[1] + '/' + q[1] : i === j ? dn + '/' + q[1] : '0/' + q[1])).join('\n[' + rsRun.key + '] ') }; }

// D-246 (U1, B): the run's progress is the kit's stepper (kit_stepper.js, kitStepper): one dot per sub-step, the three
// stages as its groups, in run order; states by colour and fill (notrun, waiting, running, done); the elapsed time on the
// running dot, the total under it. Painted into the ref setRunStep (_paintStepper) whenever this model changes.
const rsSteps = []; let rsTotal = -1;
RS.forEach((q, i) => { const sub = RSUB[q[0]], n = sub.length, done = !!rsDone[q[0]], run = !!rsRun && rsRun.key === q[0], dur = RDUR[q[0]] / 1000 / n;
  const j = run ? Math.min(n - 1, Math.floor(rsRun.f * n)) : -1;
  sub.forEach((x, k) => { const st = done || (run && k < j) ? 'done' : run && k === j ? 'running' : run ? 'waiting' : 'notrun';
    rsSteps.push({ id: q[0] + '-' + k, name: x[0], group: q[0], groupName: q[1], state: st, duration: st === 'done' ? dur : undefined,
      elapsed: st === 'running' ? Math.max(0, rsRun.f * RDUR[q[0]] / 1000 - k * dur) : undefined,
      hover: st === 'notrun' && !done && i > 0 && !rsDone[RS[i - 1][0]] ? STN.notrun.toLowerCase() + ', waits for ' + RS[i - 1][1].toLowerCase() : undefined }); });
  if (done) rsTotal = Math.max(0, rsTotal) + RDUR[q[0]] / 1000; else if (run) rsTotal = Math.max(0, rsTotal) + rsRun.f * RDUR[q[0]] / 1000; });
this._rsModel = { steps: rsSteps, total: rsTotal, motion: s.motion !== false && !this._lgCalm() };

// on a cluster: the folders on the cluster, the environments, the submission settings, and the file (config.py SCHEMA keys)
const CL0 = syn ? { max_cores: SY.cluster.max_cores, driver: SY.cluster.driver.ncpus, tn: SY.cluster.trial.ncpus, tmem: SY.cluster.trial.mem, twall: SY.cluster.trial.walltime,
    queue: SY.cluster.trial.queue, conc: SY.cluster.max_concurrent_trials, resub: SY.cluster.trial.max_resubmits, totwall: SY.cluster.max_total_walltime_h, bfn: SY.cluster.best_fit.ncpus }
  : { max_cores: 200, driver: 4, tn: 16, tmem: '64gb', twall: '24:00:00', queue: 'cpu', conc: 10, resub: 2, totwall: 300, bfn: 16, capA1: null, capA2: null, capA5: null };
const cl = Object.assign({}, CL0, s.cl || {});
const setCl = (k, v) => { const o = Object.assign({}, (this.state || {}).cl || {}); o[k] = v; this.setState({ cl: o, copied: false }); };
const stepInt = (k, dv, lo) => ({ minus: () => setCl(k, Math.max(lo, cl[k] - dv)), plus: () => setCl(k, cl[k] + dv) });
const cyc = (k, opts) => { const i = Math.max(0, opts.indexOf(cl[k])); return { minus: () => setCl(k, opts[(i + opts.length - 1) % opts.length]), plus: () => setCl(k, opts[(i + 1) % opts.length]) }; };
const MEMS = ['16gb', '32gb', '64gb', '96gb', '128gb'], WALLS = ['06:00:00', '12:00:00', '24:00:00', '48:00:00', '120:00:00'], QUEUES = ['cpu', 'intel'], CAPS = [null, 16, 32, 64, 128, 256];
const bankN = syn ? SY.bank_ncpus : 8, verifyN = syn ? 0 : 4;      // the other sized jobs (synthetic.bank_job.ncpus; sim.ncpus, bank.verify.ncpus)
const clDef = [['max_cores', 'Cores in total', cl.max_cores + ' cores', stepInt('max_cores', 4, 1)], ['driver_ncpus', 'Cores of the sequencer', cl.driver + ' cores', stepInt('driver', 1, 1)],
  ['trial_ncpus', 'Cores per trial', cl.tn + ' cores', stepInt('tn', 2, 1)], ['trial_mem', 'Memory per trial', cl.tmem, cyc('tmem', MEMS)],
  ['trial_walltime', 'Wall time per trial', cl.twall, cyc('twall', WALLS)], ['queue', 'Queue', cl.queue, cyc('queue', QUEUES)],
  ['max_concurrent_trials', 'Trials at once', '' + cl.conc, stepInt('conc', 1, 1)], ['max_resubmits', 'Resubmissions', '' + cl.resub, stepInt('resub', 1, 0)],
  ['max_total_walltime_h', 'Search time limit', cl.totwall + ' h', stepInt('totwall', 10, 10)], ['best_fit_ncpus', 'Cores per best-fit member', cl.bfn + ' cores', stepInt('bfn', 2, 1)]];
const capRows = syn ? [] : [['capA1', 'A1'], ['capA2', 'A2'], ['capA5', 'A5']].map((q) => ({ id: q[0], label: 'Own cap of the search ' + arm(q[1]),
  pid: 'search_max_cores', value: cl[q[0]] == null ? 'none' : cl[q[0]] + ' cores', exOn: true, ex: this._ex('search_max_cores'), exAria: 'Explain: own cap of a search', tour: 'cl-' + q[0], ...cyc(q[0], CAPS) }));
const clRows = clDef.map((q) => Object.assign({ pid: q[0], id: q[0], label: q[1], value: q[2], exOn: true, ex: this._ex(q[0]), exAria: 'Explain: ' + this._plain(q[1]), tour: 'cl-' + q[0] }, q[3])).concat(capRows);
// config.validate's cross rule (hpc/pipeline/config.py validate): max_cores >= driver.ncpus + the largest sized job
// (_SIZED_JOBS: search.trial.ncpus, best_fit.ncpus, sim.ncpus, bank.verify.ncpus; _SIZED_JOBS_SYNTHETIC: trial, best fit,
// synthetic.bank_job.ncpus); and _recorded_cross_checks: each search's own cap holds max(trial, best fit) and fits in
// max_cores - driver.ncpus
const sized = (syn ? [['a trial', cl.tn], ['a best-fit member', cl.bfn], ['a bank job', bankN]]
  : [['a trial', cl.tn], ['a best-fit member', cl.bfn], ['a simulation task', bankN], ['the bank check', verifyN]]);
const big1 = sized.reduce((m, q) => q[1] > m[1] ? q : m, sized[0]);
const clProbs = [];
if (cl.max_cores < cl.driver + big1[1]) clProbs.push('Cores in total (' + cl.max_cores + ') cannot hold the sequencer’s job (' + cl.driver + ' cores) and the largest job ('
  + big1[1] + ' cores, ' + big1[0] + ').');
if (!syn) { const largest = Math.max(cl.tn, cl.bfn), room = cl.max_cores - cl.driver;
  [['capA1', 'A1'], ['capA2', 'A2'], ['capA5', 'A5']].forEach((q) => { const c = cl[q[0]]; if (c == null) return;
    if (c < largest) clProbs.push('The search ' + arm(q[1]) + ': its own cap of ' + c + ' cores cannot hold its largest job (' + largest + ' cores).');
    if (c > room) clProbs.push('The search ' + arm(q[1]) + ': its own cap of ' + c + ' cores exceeds what the project’s jobs share (' + room + ' cores: the total less the sequencer’s).'); }); }
const P_ = syn ? { sbi: '/home/you/sbitool', work: '/home/you/projects/' + SY.dataset, banks: '/home/you/banks', runs: '/home/you/runs/' + SY.dataset, tune: '/home/you/tune/' + SY.dataset }
  : { sbi: '/home/you/sbitool', work: '/home/you/projects/cortical', banks: '/home/you/banks', runs: '/home/you/runs/cortical', tune: '/home/you/tune/cortical',
      simMain: '/home/you/simulations/cortical_v2', simOut: '/home/you/projects/cortical/sim_out', recs: '/home/you/recordings/cortex_div21' };
const ENVS = syn ? SY.cluster.envs : { extract: 'sbi_export', train: 'sbi_env' };
const BF0 = syn ? SY.cluster.best_fit : { split_seed: 1, member_seeds: [1, 2, 3, 4, 5], passes: 40.0, epochs: 40, patience_epochs: 10, n_posterior_draws: 512, mem: '64gb', walltime: '120:00:00', resubmit_node_faults: true };
const DRV0 = syn ? SY.cluster.driver : { mem: '16gb', walltime: '24:00:00', poll_seconds: 60 };
const TR0 = syn ? SY.cluster.trial : { passes: 6.0, epochs: 20 };
const clFile = Object.assign(syn ? { kind: 'synthetic', dataset: SY.dataset } : { dataset: 'cortical' }, {
  paths: { sbi_dir: P_.sbi, work_root: P_.work, banks_root: P_.banks, runs_root: P_.runs, tune_root: P_.tune },
  envs: { extract: ENVS.extract, train: ENVS.train } },
  syn ? { synthetic: { bank_job: { ncpus: bankN } } } : { real: { cohort_config: P_.recs + '/cohort.json', extract_root: P_.recs },
    sim: { sim_main: P_.simMain, out_root: P_.simOut, ncpus: bankN }, bank: { verify: { ncpus: verifyN } },
    searches: [['S-A1', 'capA1'], ['S-A2-only', 'capA2'], ['S-A5-only', 'capA5']].map((q) => ({ name: q[0], campaign: q[0], max_cores: cl[q[1]] })) },
  { search: { max_concurrent_trials: cl.conc, max_total_walltime_h: cl.totwall,
      trial: { passes: TR0.passes, epochs: TR0.epochs, ncpus: cl.tn, mem: cl.tmem, walltime: cl.twall, queue: cl.queue, max_resubmits: cl.resub } },
    best_fit: { split_seed: BF0.split_seed, member_seeds: BF0.member_seeds, passes: BF0.passes, epochs: BF0.epochs, patience_epochs: BF0.patience_epochs,
      n_posterior_draws: BF0.n_posterior_draws, ncpus: cl.bfn, mem: BF0.mem, walltime: BF0.walltime, queue: cl.queue, max_resubmits: cl.resub,
      resubmit_node_faults: BF0.resubmit_node_faults },
    driver: { queue: cl.queue, ncpus: cl.driver, mem: DRV0.mem, walltime: DRV0.walltime, poll_seconds: DRV0.poll_seconds },
    resources: { max_cores: cl.max_cores } });
const clJson = JSON.stringify(clFile, null, 2);
const clFolders = (syn ? [['data_folder_simulations', 'Folder of the simulations', P_.banks + '/' + SY.dataset + '_sim', 'paths.banks_root'],
    ['data_folder_recordings', 'Folder of the recordings', P_.banks + '/' + SY.dataset + '_real_<cohort>', 'paths.banks_root']]
  : [['data_folder_simulations', 'Folder of the simulations', P_.simMain, 'sim.sim_main, sim.out_root'], ['data_folder_recordings', 'Folder of the recordings', P_.recs, 'real.extract_root, real.cohort_config']])
  .concat([['work_folder', 'Work folders', P_.work + ' · ' + P_.runs + ' · ' + P_.tune, 'paths.work_root, runs_root, tune_root'],
    ['python_environment', 'Python environments', ENVS.extract + ' (the sequencer, the banks) · ' + ENVS.train + ' (the training)', 'envs.extract, envs.train']])
  .map((q) => ({ id: q[0], label: q[1], value: q[2], keys: q[3], ex: this._ex(q[0]), exAria: 'Explain: ' + this._plain(q[1]), tour: 'clf-' + q[0] }));
const clDone = s.clDone || {};
const CLCMD = { smoke: 'python3 hpc/pipeline/tests/test_smoke_pipeline.py   (and the other smoke tests of that folder, one file each: no single command yet)',
  dry: 'python3 hpc/pipeline/pipeline.py run --config <project>.json --dry-run', full: 'python3 hpc/pipeline/pipeline.py submit --config <project>.json' };
const clStages = RS.map((q, i) => { const done = !!clDone[q[0]], open = (i === 0 || !!clDone[RS[i - 1][0]]) && !clProbs.length;
  return { num: i + 1, label: q[1], id: q[2], desc: RDESC[q[0]], cmd: CLCMD[q[0]], ex: this._ex(q[2]), exAria: 'Explain: ' + this._plain(q[1]), tour: 'cs-' + q[0],
    state: done ? STN.done : open ? STN.notrun + ': run it there, then mark it done' : clProbs.length ? STN.blocked + ': the settings have a problem' : STN.blocked + ': waits for ' + RS[i - 1][1].toLowerCase(),
    btn: done ? STN.done : 'Mark as done', dis: done || !open ? 'true' : 'false', o: open || done ? 1 : 0.5, mark: done ? 'var(--accent)' : 'transparent',
    mark2: () => { const st = this.state || {}, dn = Object.assign({}, st.clDone || {}); if (dn[q[0]] || !open) return; dn[q[0]] = true; this.setState({ clDone: dn }); } }; });
const copy = () => { if (clProbs.length) return; try { if (typeof navigator !== 'undefined' && navigator.clipboard) navigator.clipboard.writeText(clJson); } catch (e) {} this.setState({ copied: true }); };

// the model builder (D-195): the joint encoder and flow, drawn from their hyper-parameters
const pyround = (x) => { const f = Math.floor(x), r = x - f; return r > 0.5 ? f + 1 : r < 0.5 ? f : (f % 2 === 0 ? f : f + 1); };
const hp = Object.assign({ d: 4, wm: 2, fam: 0, E: 16, fus: 0, pool: 1, drop: 0.1, K: 6, hf: 128, hl: 2 }, s.hp || {});
const W0 = 16, GW = 16, WIN = syn ? SY.W : 256, BINS = 10;
const nBlocks = Math.pow(2, hp.d);
const bwid = [];
for (let j = 0; j < nBlocks; j++) { const k = pyround(Math.log(j + 1) / Math.log(hp.wm)); const wi = pyround(W0 * Math.pow(hp.wm, k));
  const g = Math.min(GW, wi); bwid.push(Math.max(g, pyround(wi / g) * g)); }
const stW = [], stN = [];
bwid.forEach((w) => { if (stW.length && stW[stW.length - 1] === w) stN[stN.length - 1]++; else { stW.push(w); stN.push(1); } });
const L0 = Math.ceil(WIN / 4), stL = [];
stW.reduce((L) => { const n = Math.ceil(L / 2); stL.push(n); return n; }, L0);
const nSt = stW.length, nOps = hp.pool ? 3 : 1, fusedW = hp.fus ? stW : [stW[nSt - 1]];
const headIn = nOps * fusedW.reduce((x, y) => x + y, 0);
const wMax = stW[nSt - 1];
const hOf = (w) => wMax > W0 ? 22 + 78 * Math.log(w / W0) / Math.log(wMax / W0) : 60;
const pickG = (c) => { for (let G = Math.min(Math.max(1, Math.floor(c / 16)), 32); G > 0; G--) { if (c % G === 0) return G; } return 1; };
const barW = Math.max(2, Math.floor(200 / nBlocks));
let prevBW = -1;
const encBars = bwid.map((w) => { const first = w !== prevBW; prevBW = w; return { h: hOf(w).toFixed(1), w: barW, gap: first ? 4 : 1 }; });
const zDots = []; for (let i = 0; i < hp.E; i++) zDots.push({ i });
// read only in every layer and workflow (the user, 2026-11-29 10:23): the layout draws a model, it never edits one
const stepper = (k, lo, hi, dv, fmt) => ({ value: fmt ? fmt(hp[k]) : '' + hp[k] });
const toggle = (k, names) => ({ value: names[hp[k]] });
const hpRows = [['Encoder', 'Depth', stepper('d', 3, 6, 1, (v) => Math.pow(2, v) + ' blocks')], ['', 'Width multiplier', stepper('wm', 1.5, 3, 0.25)],
  ['', 'Block family', toggle('fam', ['ResNet', 'ResNeXt'])], ['', 'Embedding size', stepper('E', 8, 16, 2)],
  ['', 'Head reads', toggle('fus', ['last stage', 'every stage'])], ['', 'Head pooling', toggle('pool', ['mean', 'mean, max, std'])],
  ['', 'Dropout', stepper('drop', 0, 0.3, 0.1)],
  ['Flow', 'Transforms', stepper('K', 4, 12, 1)], ['', 'Hidden features', stepper('hf', 64, 256, 32)], ['', 'Hidden layers', stepper('hl', 1, 4, 1)],
  ['', 'Spline bins', { value: '' + BINS }], ['Ensemble', 'Members', { value: '' + (syn ? SY.members : 5) }]]
  .map((r, i) => { const id = ['depth_exponent', 'width_multiplier', 'block_family', 'embedding_size', 'head_fusion', 'head_pool_ops', 'dropout',
      'num_transforms', 'hidden_features', 'conditioner_hidden_layers', 'num_bins', 'members'][i];
    // selecting a value shows its explanation in the layout's text panel (it changes nothing: the layout stays read only)
    const pick = () => this.setState({ archEx: id, comp: null }); pick.exId = id;
    return Object.assign({ head: r[0], dHead: r[0] ? 'block' : 'none', label: r[1], id, pick, pressed: s.archEx === id ? 'true' : 'false',
      vc: s.archEx === id ? 'var(--accent)' : 'var(--ink)' }, r[2]); });

// where the reader is inside the model: [] | [enc] | [enc, stem|head] | [enc, block, i] | [flow] | [flow, tr, k]
let apath = s.path || [];
if (apath[1] === 'block' && apath[2] >= nSt) apath = ['enc', 'block', nSt - 1];
if (apath[1] === 'tr' && apath[2] >= hp.K) apath = ['flow', 'tr', hp.K - 1];
const goP = (pth) => () => this.setState({ path: pth, comp: null, archEx: null });
const adepth = Math.min(2, apath.length);
const scene = adepth === 0 ? 'top' : adepth === 1 ? apath[0] : 'parts';
const sc = (name, dS) => { const on = scene === name; return { o: on ? 1 : 0, sc: on ? 1 : (dS < adepth ? 2.8 : 0.5), pe: on ? 'auto' : 'none' }; };
const scTop = sc('top', 0), scEnc = sc('enc', 1), scFlow = sc('flow', 1), scParts = sc('parts', 2);
const topOrigin = apath[0] === 'flow' ? '72% 50%' : '32% 50%';
const encOrigin = (apath[1] === 'stem' ? 8 : apath[1] === 'head' ? 92 : 14 + 72 * ((apath[2] || 0) + 0.5) / nSt).toFixed(0) + '% 62%';
const flowOrigin = (20 + 60 * ((apath[2] || 0) + 0.5) / hp.K).toFixed(0) + '% 55%';
const encStages = stW.map((w, i) => ({ label: 'Stage ' + (i + 1), l1: w + ' ch', l2: '× ' + stN[i], l3: 'len ' + stL[i], h: (70 + 1.5 * hOf(w)).toFixed(0),
  grow: Math.max(1, Math.min(6, stN[i])), pick: goP(['enc', 'block', i]) }));
const flowTiles = []; for (let k = 0; k < hp.K; k++) flowTiles.push({ num: k + 1, pick: goP(['flow', 'tr', k]) });

// the components of the part being looked at
const P = (key, label, sub) => ({ key, label, sub });
let parts = [], partsTitle = '', shortcut = '', partsNote = '', levelKey = adepth === 0 ? 'model' : apath[0];
if (adepth === 2 && apath[1] === 'stem') { levelKey = 'stem'; partsTitle = 'Stem';
  parts = [P('pad', 'Pad', 'so the output is a quarter as long'), P('conv', 'Convolution', '1 → ' + W0 + ' channels · kernel 5 · stride 4'),
    P('gn', 'Group norm', pickG(W0) + ' group' + (pickG(W0) > 1 ? 's' : '') + ' of ' + W0 / pickG(W0)), P('relu', 'ReLU', 'max(0, x)')];
  partsNote = WIN + ' bins in → ' + W0 + ' channels of length ' + L0 + ' out.';
} else if (adepth === 2 && apath[1] === 'head') { levelKey = 'head'; partsTitle = 'Head';
  parts = [P('pool', 'Pool over time', (hp.pool ? 'mean, max, std' : 'mean') + ' · ' + (hp.fus ? 'each of the ' + nSt + ' stages' : 'the last stage'))];
  if (hp.fus) parts.push(P('ln', 'Layer norm', 'one per stage'));
  if (hp.fus || nOps > 1) parts.push(P('cat', 'Concatenate', headIn + ' numbers'));
  parts.push(P('lin', 'Linear', headIn + ' → ' + hp.E), P('l2', 'Normalise', 'to unit length'));
  partsNote = 'Feature maps in → the embedding z, ' + hp.E + ' numbers, out.';
} else if (adepth === 2 && apath[1] === 'block') { levelKey = 'block';
  const i = apath[2], w = stW[i], inC = i === 0 ? W0 : stW[i - 1], G = pickG(w), gtxt = G + ' group' + (G > 1 ? 's' : '') + ' of ' + w / G;
  partsTitle = 'Stage ' + (i + 1) + ', first block';
  if (hp.fam === 0) parts = [P('pad', 'Pad', 'so the length halves'), P('conv', 'Convolution', inC + ' → ' + w + ' · kernel 3 · stride 2'), P('gn', 'Group norm', gtxt),
    P('relu', 'ReLU', 'max(0, x)'), P('conv', 'Convolution', w + ' → ' + w + ' · kernel 3'), P('gn0', 'Group norm', gtxt + ' · starts at zero')];
  else parts = [P('conv1', '1×1 convolution', inC + ' → ' + w), P('gn', 'Group norm', gtxt), P('relu', 'ReLU', 'max(0, x)'), P('pad', 'Pad', 'so the length halves'),
    P('gconv', 'Grouped convolution', w / Math.min(GW, w) + ' groups of ' + Math.min(GW, w) + ' · kernel 3 · stride 2'), P('gn', 'Group norm', gtxt), P('relu', 'ReLU', 'max(0, x)'),
    P('conv1', '1×1 convolution', w + ' → ' + w), P('gn0', 'Group norm', gtxt + ' · starts at zero')];
  parts.push(P('add', 'Add the shortcut', 'main path + shortcut'), P('relu', 'ReLU', 'max(0, x)'));
  if (hp.drop > 0) parts.push(P('drop', 'Dropout', 'p = ' + hp.drop));
  shortcut = 'Shortcut: 1×1 convolution with stride 2 (' + inC + ' → ' + w + ' channels), then group norm';
  partsNote = 'Length ' + (i === 0 ? L0 : stL[i - 1]) + ' in → ' + stL[i] + ' out. ' + (stN[i] > 1 ? 'The other ' + (stN[i] - 1) + ' block' + (stN[i] > 2 ? 's' : '')
    + ' of this stage keep the length (stride 1, no padding step) and use the input itself as the shortcut.' : 'It is the only block of this stage.');
} else if (adepth === 2 && apath[0] === 'flow') { levelKey = 'tr'; const k = apath[2];
  partsTitle = 'Transform ' + (k + 1) + ' of ' + hp.K;
  parts = [P('mlp', 'Conditioner', hp.hl + ' hidden layer' + (hp.hl > 1 ? 's' : '') + ' of ' + hp.hf + ' · masked'), P('sp', 'Spline parameters', (3 * BINS - 1) + ' per parameter'),
    P('rqs', 'Monotonic spline', BINS + ' bins on [−5, 5]')];
  partsNote = 'This transform reads the parameters in ' + (k % 2 === 0 ? 'ascending' : 'descending') + ' order; the order alternates from one transform to the next.';
}
const comp = s.comp == null ? null : s.comp;
const DESC = {
  model: ['The joint model', 'Two networks trained together. The encoder turns a window of activity into a few numbers; the flow turns those numbers into a probability distribution over the parameters.',
    WIN + ' bins → ' + hp.E + ' numbers → a distribution over the parameters. Several such pairs, trained from different seeds, are averaged with equal weight.',
    'Trained jointly, the encoder learns the summary that the flow needs instead of one fixed in advance.'],
  enc: ['The encoder', 'A 1-D convolutional network. It reads the window through a stem, a body of residual blocks arranged in stages, and a head.',
    nBlocks + ' blocks in ' + nSt + ' stage' + (nSt > 1 ? 's' : '') + ', ' + W0 + ' to ' + wMax + ' channels; the length goes from ' + L0 + ' to ' + stL[nSt - 1] + '.',
    'Each stage halves the length and widens the channels: early stages see fine timing, late stages see the whole window.'],
  flow: ['The flow', 'A neural spline flow: a chain of invertible transforms that reshapes simple noise into the posterior over the parameters, given the encoder’s numbers.',
    hp.K + ' transforms; the parameters are first mapped from their ranges to an unbounded space, and the far end is standard normal noise.',
    'Every transform can be inverted and its change of volume is cheap to compute, so one network both gives the density of any parameter vector and draws samples.'],
  stem: ['The stem', 'The first layer: one strided convolution that turns the raw trace into feature channels and shortens it.', 'It divides the length by 4.',
    'The body then works on a shorter, richer signal, which costs less than convolving the raw trace many times.'],
  block: ['A residual block', 'A short stack of convolutions whose output is added to its own input.', hp.fam === 0 ? 'ResNet family: two 3-wide convolutions.'
    : 'ResNeXt family: a 1×1 convolution, a grouped 3-wide convolution, a 1×1 convolution.',
    'A block only has to learn a correction to its input, which keeps deep networks trainable.'],
  head: ['The head', 'Turns the feature maps into the embedding: it summarises each channel over time, then mixes the summaries with one linear layer.', headIn + ' numbers → ' + hp.E + '.',
    'Pooling over time makes the embedding independent of where in the window a pattern occurs.'],
  tr: ['One transform', 'Each parameter is passed through its own monotonic spline, whose shape is set by a small network that sees the parameters before it and the encoder’s numbers.', '',
    'Monotonic means invertible; reading only the earlier parameters makes the change of volume a simple product.'],
  pad: ['Padding', 'Zeros added at both ends of the signal before a strided convolution.', 'Chosen so that the output length is the input length divided by the stride, rounded up, and so that the main path and the shortcut end with the same length.', 'Without it the two paths of a block could not be added.'],
  conv: ['Convolution', 'Each output sample is a weighted sum of a few neighbouring input samples across all input channels; the weights are learned and shared along time.', 'No bias term: the normalisation that follows has its own offset.', 'It detects a local temporal pattern wherever it occurs in the window.'],
  conv1: ['1×1 convolution', 'A convolution of width 1: at each time step, a learned linear mix of the channels.', 'It changes the number of channels without looking at neighbouring time steps.', 'It lets the grouped convolution between the two work at the stage’s width.'],
  gconv: ['Grouped convolution', 'The channels are split into groups and each group is convolved on its own.', 'Groups of ' + GW + ' channels.', 'Several narrow convolutions cost fewer weights than one wide one of the same total width.'],
  gn: ['Group normalisation', 'The channels are split into groups; within each group the activations of one window are brought to zero mean and unit variance, then given a learned scale and offset.', 'About 16 channels per group, at most 32 groups.', 'It uses only the window itself, never the rest of the batch, so the network behaves the same during training and in use.'],
  gn0: ['Group normalisation, starting at zero', 'The same normalisation, but its learned scale starts at 0.', 'It is the last layer of the main path.', 'At the start the main path outputs zero, so the block passes its input through unchanged and the deep network begins as a shallow one.'],
  relu: ['ReLU', 'Keeps positive values and sets negative ones to zero.', '', 'It is the non-linearity: without it the stack of convolutions would collapse into a single linear filter.'],
  add: ['Adding the shortcut', 'The output of the main path and the shortcut are summed sample by sample.', 'The shortcut is the input itself, or a 1×1 convolution of it when the length or the number of channels changes.', 'The gradient reaches early layers directly through the sum.'],
  drop: ['Dropout', 'During training a random share of the activations is set to zero.', 'Share: ' + hp.drop + '. It is switched off when the model is used.', 'It discourages the network from relying on any single feature.'],
  pool: ['Pooling over time', 'Each channel is reduced to one number per statistic: its mean, and optionally its maximum and its standard deviation, along the window.', '', 'The mean says how much of a pattern there is, the maximum whether it ever occurs strongly, the standard deviation how unevenly.'],
  ln: ['Layer normalisation', 'The pooled numbers of one stage are brought to zero mean and unit variance.', 'One per stage, only when the head reads every stage.', 'It balances stages of different widths so that the wide late stages do not drown the fine early ones.'],
  cat: ['Concatenation', 'The pooled numbers are put side by side in one vector.', headIn + ' numbers.', ''],
  lin: ['Linear layer', 'A learned linear map with an offset and no non-linearity after it.', headIn + ' → ' + hp.E + ' numbers.', 'It decides which combinations of features form the embedding.'],
  l2: ['Normalisation to unit length', 'The embedding is divided by its length.', 'Every embedding lies on the unit sphere.', 'Distances between embeddings then depend on direction only, which the encoder’s own loss compares.'],
  mlp: ['The conditioner', 'A small fully connected network with masked weights.', 'Inputs: the parameters that come earlier in this transform’s order, and the ' + hp.E + ' numbers of the embedding.', 'The mask guarantees that the spline of one parameter never depends on that parameter itself or on later ones.'],
  sp: ['Spline parameters', 'The numbers that define each spline: the widths and heights of its bins and the slopes at the knots between them.', BINS + ' widths, ' + BINS + ' heights and ' + (BINS - 1) + ' slopes for each parameter.', ''],
  rqs: ['Monotonic rational-quadratic spline', 'A smooth, strictly increasing curve made of ' + BINS + ' pieces, each a ratio of two quadratics.', 'It acts on [−5, 5]; values outside are left unchanged.', 'It can bend a distribution into almost any shape while staying exactly invertible.'],
};
const dsc = DESC[comp || levelKey] || DESC.model;
const partItems = parts.map((q, i) => ({ label: q.label, sub: q.sub, border: comp === q.key && s.compI === i ? 'var(--accent)' : 'var(--line)',
  pick: () => this.setState({ comp: q.key, compI: i, archEx: null }), arrow: i === 0 ? 'none' : 'block' }));
const crumbs = [{ label: 'Model', pick: goP([]) }];
if (adepth >= 1) crumbs.push({ label: apath[0] === 'enc' ? 'Encoder' : 'Flow', pick: goP([apath[0]]) });
if (adepth >= 2) crumbs.push({ label: partsTitle, pick: goP(apath) });
if (comp) crumbs.push({ label: dsc[0], pick: () => {} });
crumbs.forEach((c, i) => { c.sep = i === 0 ? 'none' : 'inline'; c.weight = i === crumbs.length - 1 ? 600 : 400; });

// a run and its progress (D-192): one record, three levels of information, one per layer
const DUR = 9000, NNET = 5;
const run = () => { if (this._run) return; const t0 = Date.now(); this.setState({ ran: false, prog: 0 });
  this._run = setInterval(() => { const f = Math.min(1, (Date.now() - t0) / DUR);
    if (f >= 1) { clearInterval(this._run); this._run = null; this.setState({ prog: 1, ran: true }); }
    else this.setState({ prog: f }); }, 150); };
const prog = s.prog == null ? null : s.prog, pf = prog || 0, running = prog != null && prog < 1;
const pst = [['Windows', 0.08, 'Cutting the recording into windows'], ['Sampling', 0.8, 'Asking the model about each window'],
  ['Pooling', 0.04, 'Putting the windows together'], ['Checks', 0.08, 'Checking each window against the model']];
let acc = 0, pi = pst.length - 1, pin = 1;
for (let i = 0; i < pst.length; i++) { if (pf < acc + pst[i][1]) { pi = i; pin = (pf - acc) / pst[i][1]; break; } acc += pst[i][1]; }
const secLeft = Math.max(1, Math.ceil((1 - pf) * DUR / 1000)), secDone = Math.floor(pf * DUR / 1000);
const total = pi === 1 ? nWin * NNET : nWin, done = Math.min(total, Math.floor(pin * total));
const net = Math.min(NNET, Math.floor(pin * NNET) + 1);
const progStages = pst.map((x, i) => ({ label: (i + 1) + ' ' + x[0], weight: running && i === pi ? 600 : 400,
  color: !running || i < pi ? 'var(--muted)' : i === pi ? 'var(--ink)' : 'var(--muted)', o: running && i > pi ? 0.55 : 1 }));
const progText = prog == null ? '' : running ? pst[pi][2] : STN.done;
const progEta = prog == null ? '' : !running ? 'finished in ' + Math.round(DUR / 1000) + ' s'
  : pf < 0.04 ? 'estimating the time left' : 'about ' + secLeft + ' s left';
const progCount = running ? 'step ' + (pi + 1) + ' of ' + pst.length + ' · ' + done + ' of ' + total
  + (pi === 1 ? ' window–network pairs' : ' windows') + ' · ' + secDone + ' s elapsed'
  : 'all ' + pst.length + ' steps · ' + nWin + ' windows · ' + NNET + ' networks';
const rate = secDone > 0 && pi === 1 ? Math.round(done / Math.max(0.2, pin * pst[1][1] * DUR / 1000)) : null;
const progDetail = (pi === 1 && running ? 'network ' + net + ' of ' + NNET + ' · ' + SRC.draws + ' draws per window' : 'networks: ' + NNET + ' · ' + SRC.draws + ' draws per window')
  + '\n' + (rate ? rate + ' window–network pairs per second' : running ? 'rate: not yet measured' : Math.round(DUR / 1000) + ' s in all')
  + ' · ' + (pi === 3 || !running ? Math.round((running ? pin : 1) * 5) + ' windows flagged so far' : 'no window checked yet')
  + '\n[infer] ' + (running ? pst[pi][0].toLowerCase() + ': ' + done + '/' + total : 'written: 4 files');
const lvl = layer === 'guided' ? 0 : layer === 'standard' ? 1 : 2;

// the settings of a step (D-193): each with what it does, what it works with, what it changes
const FIXED = 'fixed by the model';
const CFG = {
  // spike detection: the four keys of the detection block, at the code's defaults (DETECTION_DEFAULT: by_channel, neg, 5.0, 1.0 ms);
  // their texts come from the shared explanations (explainFor at the standard level)
  // the Processing step (D-232): the settings of the recording, of the regions and of the preprocessing, in one window;
  // they are set in the Processing layout (or come with the model) and are shown here read only
  proc: [['Detection method', syn ? 'no counterpart: the windows are simulated' : 'by channel', 'set in Processing', null, null, null, 'detect_method'],
   ['Peak sign', syn ? 'no counterpart' : 'negative peaks', 'set in Processing', null, null, null, 'detect_peak_sign'],
   ['Detection threshold', syn ? 'no counterpart' : '5 noise levels', 'set in Processing', null, null, null, 'detect_threshold'],
   ['Peak isolation window', syn ? 'no counterpart' : '1.0 ms', 'set in Processing', null, null, null, 'detect_exclude_sweep_ms'],
   ['Excluded electrodes', syn ? 'no counterpart' : 'none', 'set in Processing',
    'Electrodes you take out by hand. They are treated exactly like electrodes that are too quiet: they enter no region.',
    'The rate threshold and the number of electrodes per region: together they decide which regions can be formed.',
    'The regions, hence the traces, the windows and the posterior. If too many are excluded no complete region is left and the run is refused.', 'excluded_electrodes'],
   ['Rate threshold', syn ? 'no counterpart' : '0.1 Hz', FIXED,
    'An electrode that fires below this rate over the recording is not used.',
    'Spike detection (fewer detected spikes, fewer usable electrodes) and your excluded electrodes.',
    'Which electrodes can enter a region.', 'mfr_threshold_hz'],
   ['Electrodes per region', SRC.ne, FIXED,
    'Each region pools the spikes of this many neighbouring electrodes into one trace, divided by this number.',
    'The rate threshold and the excluded electrodes: a region needs this many usable electrodes.',
    'The scale of the trace (spikes per bin per electrode) and how many regions the probe yields.', 'electrodes_per_subset'],
   ['Bin width', SRC.bin, FIXED,
    "The spikes of a region are counted in bins of this width. A window's values are spikes per bin per electrode.",
    'The smoothing width, applied to these counts, and the window length, counted in these bins.',
    'The time resolution and the scale of what the networks see. It must equal the value used for the simulated data, which is why it is locked here.', 'w_size_s'],
   ['Smoothing width', SRC.smooth, FIXED,
    'The binned counts are smoothed with a Gaussian of this width before the networks see them.',
    'The bin width: a width much below one bin does nothing.',
    'How sharp a burst looks in the trace. Like the bin width it is set once, when the model is prepared, for simulated and recorded data alike.', 'gaussian_window_s'],
   ['Window length', SRC.win, FIXED,
    'The trace of a region is cut into windows of this length. Each window gets its own posterior.',
    'The span chosen in the Inference step: a span shorter than one window gives no window.',
    'How many windows a span yields, and how much activity each posterior is based on.', 'window_bins']],
  infer: [['Draws', SRC.draws, 'yours to change',
    'The number of samples drawn from the posterior of each window.',
    'The seed and the batch rows: the three together fix the samples exactly.',
    'How precisely medians and intervals are known. Time and memory grow in proportion.', 'n_post_draws'],
   ['Seed', SRC.seed, 'yours to change',
    'Starts the random number generator of the sampling.',
    'Draws and batch rows.',
    'Nothing statistical. With the same model file, seed, draws and batch rows, a run repeats bit for bit.', 'sample_seed'],
   ['Batch rows', SRC.batch, 'expert layer',
    'How many windows are sampled together in one pass.',
    'Draws and seed.',
    'Speed and memory. It also changes the individual samples, though not the distribution they come from.', 'sample_batch_rows']],
  post: [['Coordinates', 'physical units', 'yours to change',
    'Shows the parameters in their physical units, or on the 0 to 1 scale that the networks work in.',
    "The parameter ranges stored in the model file.",
    'Only how the results are displayed and exported, not the inference.', 'display_coordinates']],
};
const cfgList = CFG[stage] || [];
// the architecture layout's route (the user, 2026-11-29 10:18 and 10:23): a workflow that loads a model file shows that
// model for inspection; the one that sets up a training sends the user to the model builder to tune the search
const archLoaded = loadKeys.indexOf('model') >= 0;
// the settings menu (D-232, V1): the layer, the explanations, the motion and the palette, behind one gear in the top bar
const xpOn = s.xp === true, motionOn = s.motion !== false,   // D-246 (U13): Explanations off at first
 setOpen = !!s.setOpen && !s.wfOpen;
this._still = !motionOn;
const archExpOn = xpOn;
// ---- the search's ranges (D-232, V3.4). In a workflow where the architecture is searched and trained the window shows
// the search's space, read only, through the model builder's own space.js (builderSpace: default_joint_space by the
// problem's shape, the overrides as apply_overrides applies them, the campaigns' pins). The synthetic project's shape,
// overrides, flow and budget are its synth.json's; the illustrative example takes the code's ranges for its own shape
// (four parameters; the E anchor of the repository's project files) and the budget of those files. Ranges are set only
// in the model builder.
const SPC = this._space();
const SPX = syn ? { shape: SY.space.shape, ov: SY.space.ov, flow: SY.space.flow, camps: SY.campaigns,
    gp: { n_initial_points: SY.n_initial, gp_rounds: SY.gp_rounds, trials_per_round: SY.per_round } }
  : { shape: { p: 4, d_theta: 4, embedding_dim: 64 }, ov: {}, flow: { conditioner_hidden_layers: hp.hl, num_bins: BINS },
    camps: Object.keys(NAMES.campaigns).filter((c) => NAMES.campaigns[c].main), gp: { n_initial_points: 50, gp_rounds: 20, trials_per_round: 10 } };
const rangesOn = wf === 'full';
const spAp = SPC.applyOverrides(SPC.defaults(SPX.shape).ranges, SPX.ov, SPC.campaigns()), spR = spAp.ranges;
const lvlA = layer === 'expert' || layer === 'author';
const fmtV = (a, v) => {          // the builder's _fmtV (frame_space.js), a level shown by its label
  if (a.kind === 'cat') { const l = (a.levels || []).filter((x) => x[0] === v)[0]; return l ? l[1] : String(v); }
  if (typeof v === 'string') return v;
  if (a.kind === 'int') return String(Math.round(v));
  if (a.logUI) return v < 1e-3 ? v.toExponential(0).replace('e-', 'e−') : String(Number(v.toPrecision(2)));
  return String(Number(Number(v).toFixed(3))); };
const campLab = (c) => (NAMES.campaigns[c] || {}).label || c;
const rRow = (id, label, value, note, head, sub) => { const pick = () => this.setState({ archEx: id, comp: null }); pick.exId = id;
  return { id, labelSegs: this._segs(label), plain: this._plain(label), value, note, head: head || '', dHead: head ? 'block' : 'none', sub: sub || '', dSub: sub ? 'block' : 'none',
    pick, pressed: s.archEx === id ? 'true' : 'false', vc: s.archEx === id ? 'var(--accent)' : 'var(--ink)' }; };
const axisRow = (a, head, sub) => { const X = explainFor(XDB, a.key, layer), r = spR[a.key];
  const held = SPX.camps.filter((c) => spAp.camps[c].pinned[a.key] !== undefined);   // the campaigns that hold it, after the overrides
  let value, scale;
  if (a.kind === 'cat') { value = r.map((v) => fmtV(a, v)).join(' or '); scale = [X.unit, 'one of ' + r.length + ' levels'].filter((x) => x).join(', '); }
  else { value = r[0] === r[1] ? fmtV(a, r[0]) : fmtV(a, r[0]) + ' to ' + fmtV(a, r[1]);
    scale = [X.unit, a.prior === 'log' ? 'log scale' : a.kind === 'int' ? 'integers' : 'linear scale'].filter((x) => x).join(', '); }
  if (held.length === SPX.camps.length) { const v = spAp.camps[SPX.camps[0]].pinned[a.key]; value = 'held at ' + fmtV(a, v == null ? r[0] : v); scale = 'not searched'; }
  const where = held.length && held.length < SPX.camps.length ? ' · searched by ' + SPX.camps.filter((c) => held.indexOf(c) < 0).map(campLab).join(', ') + ' only' : '';
  return rRow(a.key, a.label, value, scale + where, head, sub); };
const fixRow = (id, v, head) => { const X = explainFor(XDB, id, layer); return rRow(id, X.name, 'fixed at ' + v, (X.unit ? X.unit + ', ' : '') + 'not searched', head); };
const oneRow = (id, v, head) => { const X = explainFor(XDB, id, layer); return rRow(id, X.name, String(v), X.unit || 'no unit', head); };
const axesOf = (b) => SPC.AXES.filter((a) => a.block === b && a.kind !== 'switch');
let rangeRows = [];
axesOf('encoder').forEach((a, i) => rangeRows.push(axisRow(a, i === 0 ? 'Encoder' : '')));
axesOf('flow').forEach((a, i) => rangeRows.push(axisRow(a, i === 0 ? 'Flow' : '')));
rangeRows.push(fixRow('conditioner_hidden_layers', SPX.flow.conditioner_hidden_layers), fixRow('num_bins', SPX.flow.num_bins));
axesOf('optimiser').forEach((a, i) => rangeRows.push(axisRow(a, i === 0 ? 'Training' : '', i === 0 && lvlA ? 'Optimiser' : '')));
if (lvlA) {
  axesOf('dsn_loss').forEach((a, i) => rangeRows.push(axisRow(a, '', i === 0 ? 'Metric term' : '')));
  axesOf('replicate').forEach((a, i) => rangeRows.push(axisRow(a, '', i === 0 ? 'Replicate term' : '')));
}
// ---- D-236 (V6.5): "The GP's search" and "Training", read only, in the workflow that searches and trains. Every value is a
// key of the configuration as hpc/pipeline/config.py (sci/pipeline) declares it, with the example project's value; the
// computed ones show their formula on hover and focus; a key the example leaves empty reads "not set"; a quantity with no
// key (the training rows, hence the steps per epoch) is not shown
const GPX = syn ? SY.gpx : SY.demo_gpx, TRX = syn ? SY.cluster.trial : TR0, BFX = syn ? SY.cluster.best_fit : BF0;
const nSearch = syn ? SY.searches.length : 3, searchKey = syn ? 'synthetic.searches' : 'searches';
const conc = syn ? SY.cluster.max_concurrent_trials : CL0.conc, totw = syn ? SY.cluster.max_total_walltime_h : CL0.totwall;
const tps = SPX.gp.n_initial_points + SPX.gp.gp_rounds * SPX.gp.trials_per_round, nMem = BFX.member_seeds.length;
const fxRow = (fid, label, value, key, formula, exid) => { const enter = () => { if ((this.state || {}).fx !== fid) this.setState({ fx: fid }); };
  const leave = () => { if ((this.state || {}).fx === fid) this.setState({ fx: null }); };
  const pick = exid ? (() => { const f = () => this.setState({ archEx: exid, comp: null }); f.exId = exid; return f; })() : enter;
  return { fid, label: this._plain(label), labelSegs: this._segs(label), value: value == null ? 'not set' : String(value), key, formula: formula || '', id: exid || '', exOn: !!exid, noEx: !exid, pick, enter, leave,
    tip: (formula ? this._plain(label) + ' = ' + formula + ' = ' + value + ' · ' : '') + 'key: ' + key, fxW: s.fx === fid ? 600 : 400 }; };
const gpRows = [fxRow('n0', 'Initial points', SPX.gp.n_initial_points, 'search.n_initial_points', '', 'n_initial_points'),
  fxRow('rounds', 'Rounds', SPX.gp.gp_rounds, 'search.gp_rounds', '', 'gp_rounds'),
  fxRow('per', 'Trials per round', SPX.gp.trials_per_round, 'search.trials_per_round', '', 'trials_per_round')]
  .concat(lvlA ? [fxRow('conc', 'Trials at once', conc, 'search.max_concurrent_trials', '', 'max_concurrent_trials'),
    fxRow('totw', 'Search time limit (h)', totw, 'search.max_total_walltime_h', '', 'max_total_walltime_h'),
    fxRow('gpseed', 'GP seed', GPX.gp_seed, 'search.gp_seed'), fxRow('trseed', 'Training seed', GPX.train_seed, 'search.train_seed'),
    fxRow('noise', 'GP noise sigma', GPX.gp_noise_sigma, 'search.gp_noise_sigma'),
    fxRow('ap', 'Anchor: number of parameters', SPX.shape.p, 'search.shape_anchors.p', '', 'shape_anchor_p'),
    fxRow('ad', 'Anchor: d_{θ}', SPX.shape.d_theta, 'search.shape_anchors.d_theta', '', 'shape_anchor_d_theta'),
    fxRow('ae', 'Anchor: embedding dimension', SPX.shape.embedding_dim, 'search.shape_anchors.embedding_dim', '', 'shape_anchor_embedding_dim')] : []);
const bsA = SPC.BY.batch_size_npe, bsR = spR.batch_size_npe;
const trRows = [fxRow('tps', 'Trials per search', tps, 'search.n_initial_points, search.gp_rounds, search.trials_per_round',
    'initial points + rounds × trials per round = ' + SPX.gp.n_initial_points + ' + ' + SPX.gp.gp_rounds + ' × ' + SPX.gp.trials_per_round),
  fxRow('ns', 'Searches', nSearch, searchKey, 'the entries of ' + searchKey),
  fxRow('tall', 'Trials in all', tps * nSearch, 'search.n_initial_points, search.gp_rounds, search.trials_per_round, ' + searchKey, 'trials per search × searches = ' + tps + ' × ' + nSearch),
  fxRow('mem', 'Members of each ensemble', nMem, 'best_fit.member_seeds', 'the seeds of best_fit.member_seeds', 'members'),
  fxRow('fin', 'Final trainings', nMem * nSearch, 'best_fit.member_seeds, ' + searchKey, 'members × searches = ' + nMem + ' × ' + nSearch),
  fxRow('tep', 'Epochs of a trial', TRX.epochs, 'search.trial.epochs'), fxRow('tpa', 'Passes of a trial', TRX.passes, 'search.trial.passes'),
  fxRow('mep', 'Epochs of a member (bound)', BFX.epochs, 'best_fit.epochs'), fxRow('mpa', 'Passes of a member', BFX.passes, 'best_fit.passes'),
  fxRow('pat', 'Early-stopping patience (epochs)', BFX.patience_epochs, 'best_fit.patience_epochs'),
  fxRow('bs', 'Batch size', bsR.map((v) => fmtV(bsA, v)).join(', ').replace(/, ([^,]*)$/, ' or $1') + ' (searched)', 'search.space_overrides: batch_size_npe', '', 'batch_size_npe')];
const fxAll = gpRows.concat(trRows), fxCur = fxAll.filter((r) => r.fid === s.fx)[0];
const rangesNote = (syn ? 'The synthetic project’s search: its shape and its overrides.' : 'Illustrative: the code’s default ranges for a model of this shape.')
  + ' Read only: ranges are set in the model builder.' + (lvlA ? '' : ' Expert and Author also show the loss terms.');

// ---- each step's state (D-232, V3.1): done, needs attention, blocked (with the step that blocks it), not started. The
// frame shows an example project (illustrative), whose states follow what is done in the frame: the folders and the
// model file named or not, the Run step's stages, the inference run.
const clD = s.clDone || {}, runDone = !!(rsDone.full || clD.full), dryDone = !!(rsDone.dry || clD.dry), smokeDone = !!(rsDone.smoke || clD.smoke);
const ran = !!s.ran, inWf = (k) => wfDef[2].indexOf(k) >= 0, nameOf = (k) => (ALL.filter((q) => q[0] === k)[0] || [])[1];
const CARD = 'Its card has 3 of 13 fields to fill: until then the bundle is a draft.';
const ST = {};
ST.proc = loaded.recs || pfile ? ['done', syn ? 'Cohort ' + coh.name + ' read as a recording: its windows are ready.' : srcs.recs.length + ' sources (' + srcs.recs.map((q) => q.label).join(', ') + ') processed with the same settings.']
  : ['todo', 'Not set: add the sources of the recordings here.'];
ST.sim = loaded.sims || pfile ? ['done', 'The simulations are named and listed: ' + srcs.sims.length + (srcs.sims.length === 1 ? ' bank (' : ' banks (') + srcs.sims.map((q) => q.label).join(', ') + ').'] : ['todo', 'Not set: add the sources of the simulations here.'];
ST.run = runDone ? ['done', 'The smoke tests, the dry runs and the whole chain are done.'] : dryDone ? ['attn', 'The dry runs are done: run the whole chain.']
  : smokeDone ? ['attn', 'The smoke tests are done: run the dry runs.'] : ['todo', route ? 'Run the smoke tests.' : 'Not set: choose a route here, then run the smoke tests.'];
// D-238 (V9): the networks are there once trained by the workflow (the Run step's whole chain) or loaded (the model file,
// chosen in the Results step); a recording is processed in the Processing step
const modelReady = inWf('run') ? runDone : !!(loaded.model || pfile), procReady = inWf('proc') && ST.proc[0] === 'done';
ST.arch = inWf('run') ? ['attn', 'The search’s ranges are the defaults: review them in the model builder before the dry runs.']
  : modelReady ? ['todo', 'Open it to look at the loaded model.'] : ['blocked', 'Choose the model file in the Results step first.', 'results'];
ST.results = !modelReady && inWf('run') ? ['blocked', 'The networks are trained by the Run step’s whole chain.', 'run']
  : !modelReady ? ['todo', 'Not set: choose the model file here; the three layouts then open.']
  : ['todo', 'The networks are there: open the diagnostics' + (procReady ? ', the posteriors or the embeddings.' : '; the posteriors and the embeddings wait for a processed recording.')];
ST.summary = modelReady ? ['todo', 'Ready: the networks, their results and the settings on one page, to export.'] : ['blocked', 'It gathers the results, which need the networks.', 'results'];
// D-246 (U9): the states' names, one per state in every frame: Done, Flagged, Blocked, Not run
const SWORD = { done: STN.done, attn: STN.flagged, blocked: STN.blocked, todo: STN.notrun };
// the marks (D-242, GD9): the state by COLOUR alone -- a filled disc in the state's colour, no glyph, no dash; the state's
// name is in the hover and focus text of every mark. The colours are the palette's own (gen3.py state_colours)
const BADGE = { done: ['var(--st-done)', 'var(--st-done-ink)'], attn: ['var(--st-attn)', 'var(--st-attn-ink)'], blocked: ['var(--st-blocked)', 'var(--st-blocked-ink)'],
  todo: ['var(--st-todo)', 'var(--st-todo-ink)'] };
// ---- the substeps (D-236, V6.3): each step's short list, taken from what its own window holds, each with a state of the
// same four; the step's state follows from them: blocked iff it cannot start (its first substep is blocked), else needs
// attention iff one of them does, else done iff all are done, else not started
const B_ = (names) => names.map((n) => [n, 'blocked']);
const procOn = !!(loaded.recs || pfile), simOn = !!(loaded.sims || pfile), routeOn = !!route || smokeDone;
const SUB = {
  proc: procOn ? [['Recording', 'done'], ['Detection', 'done'], ['Regions', 'done'], ['Preprocessing', 'done']]
    : [['Recording', 'todo'], ['Detection', 'blocked'], ['Regions', 'blocked'], ['Preprocessing', 'blocked']],
  sim: [['Folder', simOn ? 'done' : 'todo'], ['Listing', simOn ? 'done' : 'blocked']],
  arch: inWf('run') ? [['Ranges', 'attn'], ['GP’s search', 'done'], ['Training', 'done']]
    : modelReady ? [['Encoder', 'todo'], ['Flow', 'todo']] : B_(['Encoder', 'Flow']),
  run: [['Route', routeOn ? 'done' : 'todo'], ['Smoke tests', smokeDone ? 'done' : routeOn ? 'todo' : 'blocked'],
    ['Dry runs', dryDone ? 'done' : smokeDone ? 'attn' : 'blocked'], ['Whole chain', runDone ? 'done' : dryDone ? 'attn' : 'blocked']],
  // the results' three substeps (D-238, V9.2): the diagnostics need only the networks, the posteriors and the embeddings a
  // processed recording as well
  results: [['Network diagnostics', modelReady || !inWf('run') ? 'todo' : 'blocked'],
    ['Posteriors', modelReady && procReady ? 'todo' : 'blocked'], ['Embeddings', modelReady && procReady ? 'todo' : 'blocked']],
  summary: modelReady ? [['Networks', 'done'], ['Results', 'todo'], ['Export', 'todo']] : B_(['Networks', 'Results', 'Export']) };
const fromSub = (sub) => sub[0][1] === 'blocked' ? 'blocked' : sub.some((q) => q[1] === 'attn') ? 'attn' : sub.every((q) => q[1] === 'done') ? 'done' : 'todo';
const stOf = (k) => { const q = ST[k] || ['todo', ''], code = fromSub(SUB[k]); const by = code === 'blocked' ? nameOf(q[2]) : '';
  return { code, def: q[0], word: code === 'blocked' ? 'Blocked by ' + by : SWORD[code], reason: q[1], by }; };
const hovK = stageDefs.some((q) => q[0] === s.hov) ? s.hov : null, hovS = hovK ? stOf(hovK) : null;
// a substep's dot on the circle's outline: equally spaced from the top, clockwise, in the substeps' order (angle in degrees,
// 0 = up); drawn as the steps' own marks at dot size
// D-240 (V11.1): the circles are 1.8 times their former diameter (60 px); their marks, the substeps' dots and the gaps scale
// with them; on hover and focus a circle grows by HOV (none with Motion off). The names and the lines under them scale by
// about 1.5 (TXT), so that the full pipeline's two rows of three and their substeps' lists fit inside the page at 1100 x 760
const K = 1.8, DIAM0 = 60, DIAM = DIAM0 * K, HOV = 1.18, DOT = 28, ICO = 17, RAD = DIAM / 2;
// the flow's geometry (px), read by the markup and by main_check.js's model of the page
const GEO = { diam: DIAM, hov: HOV, textW: 250, nameFs: 22, nameLh: 28, descFs: 17, descLh: 23, nodeGap: 24, padY: 6, connW: 24 * K,
  dot: DOT, ico: ICO, listDot: 22, listIco: 14, rowGap: 96, listOff: 34, listFs: 14, listLh: 24, listPad: 8, padTop: 96, padBot: 16, infoH: 34, stateH: 34, navGap: 8,
  // the marks' panel (gate of V11.2): a compact two-by-two grid that opens BELOW its button, never over the flow; in the two
  // rows of the full pipeline there is no room under the button, so the button stands to the right of the last row and the
  // panel opens in the free band under the flow (siTop: from the top of the states' line)
  siRowH: 22, siPad: 6, siTopRow: -6, siGapBelow: 8 };
// the results' substeps carry their own icons (D-238, V9.2), beside their names and on their cards
// D-242 (V16.1): every substep of every step has its own icon (gen3.py SUBICON_TABLE: {step, substep, icon})
const SUBTAB = __SUBTAB__, SUBICON = {};
SUBTAB.forEach((q) => { SUBICON[q[0] + '/' + q[1]] = ICON[q[2]]; });
const subIcon = (k, name) => SUBICON[k + '/' + name] || '';
// the results' three cards (V9.2): icon, name, one line, state, the link to its layout; a blocked one says what it waits for
const RES = [['Network diagnostics', 'rdiag', 'Diagnostics.dc.html', 'The encoder and the NPE: how the two networks behave and how well they are calibrated.'],
  ['Posteriors', 'rpost', 'Posteriors.dc.html', 'The posteriors of a processed recording, window by window and pooled; the inference is run there.'],
  ['Embeddings', 'remb', 'Embeddings.dc.html', 'Where the recording’s windows fall in the encoder’s embedding, beside the simulated ones.']];
const resCards = RES.map((q, j) => { const st = SUB.results[j][1], b = BADGE[st];
  const waits = st !== 'blocked' ? '' : !modelReady ? 'Waits for the networks: ' + (inWf('run') ? 'the Run step’s whole chain.' : 'choose the model file above.')
    : !inWf('proc') ? 'Waits for a processed recording: this workflow has no Processing step.' : 'Waits for the Processing step.';
  return { name: q[0], icon: ICON[q[1]], href: q[2], line: q[3], st, word: SWORD[st], waits, waitsOn: !!waits, open: st !== 'blocked', tour: 'res-' + q[1],
    bBg: b[0], bFg: b[1], iconOn: false, o: st === 'blocked' ? 0.62 : 1, setMark: this._stMark('res-' + q[1], st, waits) }; });
// the dots of a hovered or focused step (V16.1): each large enough to hold its icon (DOT px, the icon ICO px inside), on the
// GROWN circle's outline (radius RAD x the growth), equally spaced from the top, clockwise; the state by the dot's colour
// alone, the icon in the ink that contrasts with it
const subsOf = (k, sc) => SUB[k].map((q, j, all) => { const ang = 360 * j / all.length, th = (ang - 90) * Math.PI / 180, b = BADGE[q[1]], ic = subIcon(k, q[0]), R2 = RAD * (sc || 1);
  return { name: q[0], st: q[1], word: SWORD[q[1]], ang, icon: ic, iconOn: !!ic, x: (RAD + R2 * Math.cos(th) - DOT / 2).toFixed(2) + 'px', y: (RAD + R2 * Math.sin(th) - DOT / 2).toFixed(2) + 'px',
    bBg: b[0], bFg: b[1], tip: q[0] + ': ' + SWORD[q[1]] }; });
const hovSubs = hovK ? subsOf(hovK) : [];
// the user's report of 2026-12-02: the flow is ONE row whenever it fits the window (six steps fit from about 1740 px, their
// texts then 220 px wide); else two balanced rows, with connectors only BETWEEN two steps of one row
const nF = stageDefs.length, winW = s.vw || (typeof window !== 'undefined' && window.innerWidth) || 1440;
const oneRowW = (tw) => nF * (tw + 4) + (nF - 1) * (GEO.connW + 4) + 2 * nF + GEO.connW + 80;
const fitsOne = nF <= 3 || winW >= oneRowW(220), twoRowsF = big && !fitsOne;
GEO.textW = nF > 3 && fitsOne ? 220 : 250; GEO.oneRowMin = oneRowW(220);
const flowNodes = stageDefs.map((q, i) => { const S2 = stOf(q[0]), b = BADGE[S2.code], k = q[0], on = hovK === k;
  // D-242 (V16.2): the pointer entering the circle, or the circle taking focus, plays its icon's animation once (not with
  // Motion off, not under reduced motion, not for a blocked step)
  const enter = () => { if ((this.state || {}).hov !== k) this.setState({ hov: k }); this._icoPlay(k, 0); };
  const leave = () => { if ((this.state || {}).hov === k) this.setState({ hov: null }); };
  // the full pipeline's six steps do not fit on one row at the three sizes (V11.1): two balanced rows of three, the row
  // break marked by a stub after the third step and before the fourth, with a blank of the same width at the other two
  // ends, so that the two rows' columns line up
  const two = twoRowsF, brk = Math.ceil(stageDefs.length / 2), sc = big && on && motionOn ? HOV : 1;
  return { num: i + 1, label: q[1], desc: q[2], pick: go(k), icon: ICON[k], icoW: big ? (26 * K).toFixed(1) + 'px' : '0px', key: k,
    parts: ANIMP[k].parts, icoRef: this._icoRefFn(k), anim: big && S2.code !== 'blocked' ? 'on' : 'off',
    size: big ? DIAM + 'px' : '14px', bw: big ? '2.5px' : '1.5px', connH: big ? '2px' : '1px',
    lead: two && i === 0 ? 'block' : 'none', tail: two && i === stageDefs.length - 1 ? 'block' : 'none', siHere: two && xpOn && i === stageDefs.length - 1, brkD: two && i === brk ? 'block' : 'none',
    row: two && i >= brk ? 1 : 0, bg: i === idx ? 'var(--accent)' : 'var(--ground)', dotO: (!big && i > idx) ? '0.5' : '1',
    numO: big ? 1 : 0, textO: big ? 1 : 0, textW: big ? GEO.textW + 'px' : '0px', textH: big ? (GEO.nameLh + 3 * GEO.descLh) + 'px' : '0px',
    conn: i === 0 ? 'none' : 'block', connBg: two && i === brk ? 'transparent' : 'var(--muted)', connRole: two && i === brk ? 'row-blank' : 'conn', connW: big ? GEO.connW.toFixed(1) + 'px' : '16px', connTop: big ? (GEO.padY + RAD - 1) + 'px' : '0px',
    st: S2.code, stWord: S2.word, stReason: S2.reason, bBg: b[0], bFg: b[1],
    bSize: big ? '24px' : '10px', bTop: big ? '-2px' : '-5px', bRight: big ? '-2px' : '-6px', bRing: big ? '3px' : '1.5px',
    aria: 'Step ' + (i + 1) + ': ' + q[1] + '. ' + S2.word + ': ' + S2.reason,
    tip: S2.word + ': ' + S2.reason, enter, leave, tour: 'step-' + k,
    hovW: on ? 600 : 400, stDef: S2.def, subs: subsOf(k, sc),
    // on hover or focus (the whole flow): the circle grows a little (not with Motion off), its own mark gives way to the
    // substeps' dots, and their names are listed above the circle, in the dots' order
    subOn: big && on, sc, markO: big && on ? 0 : 1 }; });
this._flowKeys = big ? flowNodes.map((f) => [f.key, f.anim]) : [];
// the four marks (D-240, V11.2): no legend line under the flow; with Explanations on, ONE small information button near it
// (id states-info) opens a small panel with the four marks, their names and one line each
const SLINE = { done: 'Finished; its results are there.', attn: 'Waits for you: a choice or a rerun.',
  blocked: 'Another step must come first.', todo: 'Nothing has been done in it yet.' };
const stLegend = ['done', 'attn', 'blocked', 'todo'].map((k) => ({ code: k, word: SWORD[k], line: SLINE[k], bBg: BADGE[k][0], bFg: BADGE[k][1], iconOn: false, icon: '' }));
const stCount = ['done', 'attn', 'blocked', 'todo'].map((k) => flowNodes.filter((f) => f.st === k).length + ' ' + SWORD[k]).filter((t) => !/^0 /.test(t)).join(' · ');
// the settings menu's handlers: the gear opens and closes it; Escape, a click outside and the gear close it, and the focus
// returns to the gear
const closeSettings = () => { this.setState({ setOpen: false }); if (this._gearEl && this._gearEl.focus) this._gearEl.focus(); };
const toggleSettings = () => { if ((this.state || {}).setOpen) closeSettings(); else this.setState({ setOpen: true, wfOpen: false, siOpen: false, tourList: false, pf: false, ex: null }); };
// the workflows' menu (D-236, V6.1): the same behaviour as the settings menu
const closeWf = () => { this.setState({ wfOpen: false }); if (this._wfBtnEl && this._wfBtnEl.focus) this._wfBtnEl.focus(); };
const toggleWf = () => { if ((this.state || {}).wfOpen) closeWf(); else this.setState({ wfOpen: true, setOpen: false, siOpen: false, tourList: false, pf: false, ex: null }); };
// the marks' information (D-240, V11.2): the same closing as the menus (Escape, a click outside, its own button; the focus
// back on the button); only with Explanations on and the whole flow shown
const twoRows = twoRowsF, siOn = xpOn && big, siOpen = siOn && !!s.siOpen && !setOpen && !s.wfOpen;
const closeSi = () => { this.setState({ siOpen: false }); if (this._siBtnEl && this._siBtnEl.focus) this._siBtnEl.focus(); };
const toggleSi = () => { if ((this.state || {}).siOpen) closeSi(); else this.setState({ siOpen: true, setOpen: false, wfOpen: false, tourList: false, pf: false, ex: null }); };
const setLayers = layers.map((l, i) => Object.assign({}, l, { id: 'settings-layer-' + ['guided', 'standard', 'expert', 'author'][i], checked: l.pressed }));
const setPalettes = palettes.map((p, i) => { const k = ['forest', 'teal', 'rose', 'olive'][i]; return Object.assign({}, p, { id: 'settings-palette-' + k, checked: k === pal ? 'true' : 'false', chk: k === pal ? 1 : 0 }); });
const toggleXp = () => this.setState({ xp: !xpOn, siOpen: false });
const toggleMotion = () => { if (motionOn) this._icoStop(); if (motionOn && this._timer) { clearInterval(this._timer); this._timer = null; } this.setState(motionOn ? { motion: false, playing: false } : { motion: true }); };
// the tutorials: the list, the coach card and the ring (shared/tour_rt.js)
const tStep = tourStep(TOURS, s.tour), tOk = tStep && tStep.expect ? !!this._tourOk[tStep.expect](s) : true;
const nm = (x) => String(x || '').replace(/@synth@/g, NAMES.presets.synth).replace(/@(A1|A2|A5)@/g, (m, k) => NAMES.arms[k]);
const tv0 = tourView(TOURS, s.tour, layer, tOk), tv = Object.assign({}, tv0, { title: nm(tv0.title), stepTitle: nm(tv0.stepTitle), text: nm(tv0.text) });
const ring = tv.on ? s.ring : null, spot = s.card || 'br';
const tourItems = tourList(TOURS).map((q) => Object.assign({}, q, { title: nm(q.title), about: nm(q.about), pick: () => this._tourStart(q.id) }));
const cfgOpen = !!s.cfg && cfgList.length > 0;
const exStd = (id, k) => { const q = explainFor(XDB, id, 'standard').sections; return (q[k] || {}).text || ''; };
const cfgItems = cfgList.map((it, i) => ({ name: it[0], value: it[1], state: it[2], what: it[3] || exStd(it[6], 0), withs: it[4] || exStd(it[6], 1), affects: it[5] || exStd(it[6], 2),
  id: it[6], ex: this._ex(it[6]), exAria: 'Explain: ' + this._plain(it[0]), whatSegs: this._segs(it[3] || exStd(it[6], 0)),
  o: cfgOpen ? 1 : 0, y: cfgOpen ? '0px' : '-12px', delay: cfgOpen ? (140 + i * 80) + 'ms' : '0ms',
  h: s.info === i ? '420px' : '0px', io: s.info === i ? 1 : 0, more: s.info === i ? 'Hide' : 'How it works', exp: s.info === i ? 'true' : 'false',
  toggle: () => this.setState({ info: s.info === i ? null : i }) }));
const exv = s.ex ? explainFor(XDB, s.ex, layer) : { name: '', unit: '', sections: [] };   // nothing selected: nothing in the closed panel
// ---- D-242 (V16.5): the project control (where the workflow control stood), its menu, the two dialogs, no project
const closePj = () => { this.setState({ pjOpen: false }); if (this._pjBtnEl && this._pjBtnEl.focus) this._pjBtnEl.focus(); };
const togglePj = () => { if ((this.state || {}).pjOpen) closePj(); else this.setState({ pjOpen: true, setOpen: false, wfOpen: false, siOpen: false, tourList: false, pf: false, ex: null }); };
const switchTo = (q) => { const st = this.state || {}, cur = st.proj === undefined ? PJ0 : st.proj, rc = (st.recent || RECENT0).filter((x) => !(x.name === q.name && x.parent === q.parent));
  this.setState({ proj: { name: q.name, parent: q.parent }, recent: (cur ? [cur] : []).concat(rc).slice(0, 4), pjOpen: false, dlg: null, nf: null, of: null, stage: 'flow', hov: null }); };
const openNew = (fromFile) => this.setState({ dlg: 'new', nf: { name: '', parent: '', fromFile: fromFile ? '' : null, recs: [], sims: [], model: '', route: null, tried: false },
  of: null, pjOpen: false, setOpen: false, wfOpen: false, siOpen: false, addSrc: null, srcErr: null, ren: null, pf: false, tourList: false, ex: null });
const openOpen = () => this.setState({ dlg: 'open', of: { path: '', tried: false }, nf: null, pjOpen: false, setOpen: false, wfOpen: false, siOpen: false, pf: false, tourList: false, ex: null });
const closeProject = () => { const st = this.state || {}, cur = st.proj === undefined ? PJ0 : st.proj, rc = st.recent || RECENT0;
  this.setState({ proj: null, recent: cur ? [cur].concat(rc.filter((x) => !(x.name === cur.name && x.parent === cur.parent))).slice(0, 4) : rc, pjOpen: false, stage: 'flow', hov: null, pf: false }); };
const nf = s.nf || {}, nfFile = nf.fromFile != null;
// the New project dialog's refusals, in the order of its fields: the project file (when it starts from one), the name, the
// path, then the folder that would be created (it must not exist with something in it)
const nfErrs = (() => { const e = [];
  if (nfFile) { const x = badPath(nf.fromFile, 'Project file'); if (x) e.push(['pn-file', x]); else if (!/\.json$/.test(String(nf.fromFile).trim())) e.push(['pn-file', 'Project file: not a .json file']); }
  const en = badName(nf.name, 'Name'), ep = badPath(nf.parent, 'Path'); if (en) e.push(['pn-name', en]); if (ep) e.push(['pn-path', ep]);
  if (!en && !ep) { const kd = fsOf(String(nf.parent).trim().replace(/\/+$/, ''))[nf.name]; if (kd === 'project' || kd === 'files') e.push(['pn-name', 'Folder: ' + String(nf.parent).trim().replace(/\/+$/, '') + '/' + nf.name + '/ exists and is not empty']); }
  return e; })();
const nfShow = (fid) => { const x = nfErrs.filter((q) => q[0] === fid)[0]; if (!x) return ''; const v = fid === 'pn-name' ? nf.name : fid === 'pn-path' ? nf.parent : nf.fromFile;
  return nf.tried || String(v || '').length > 0 ? x[1] : ''; };
const nfSet = (o) => this.setState({ nf: Object.assign({}, (this.state || {}).nf || {}, o) });
const nfTarget = nfErrs.length ? nfErrs[0][0] : '';
const createGo = () => { const st = this.state || {}, f = st.nf || {};
  if (nfErrs.length) { nfSet({ tried: true }); const doc = typeof document !== 'undefined' ? document : null, el = doc && doc.getElementById ? doc.getElementById(nfErrs[0][0]) : null; if (el && el.focus) el.focus(); return false; }
  const cur = st.proj === undefined ? PJ0 : st.proj, rc = st.recent || RECENT0;
  this.setState({ proj: { name: f.name, parent: String(f.parent).trim().replace(/\/+$/, '') }, recent: (cur ? [cur] : []).concat(rc).slice(0, 4),
    srcs: { recs: (f.recs || []).slice(), sims: (f.sims || []).slice() }, loaded: { model: !!String(f.model || '').trim() }, route: f.route || null, pfile: nfFile,
    rsDone: {}, clDone: {}, rsRun: null, seen: {}, sets: [], setI: 0, sum: null, saved: null, ran: false, prog: null, stage: 'flow', hov: null,
    dlg: null, nf: null, addSrc: null, srcErr: null, ren: null });
  if (this._pjBtnEl && this._pjBtnEl.focus) this._pjBtnEl.focus(); return true; };
const of = s.of || {}, ofPath = String(of.path || '').trim().replace(/\/+$/, ''), ofKind = kindAt(ofPath);
const ofErr = badPath(of.path, 'Folder') || (ofKind === 'project' ? '' : 'Folder: no project.json in ' + ofPath + '/');
const openGo = () => { const st = this.state || {}; if (ofErr) { this.setState({ of: Object.assign({}, st.of || {}, { tried: true }) });
    const doc = typeof document !== 'undefined' ? document : null, el = doc && doc.getElementById ? doc.getElementById('po-path') : null; if (el && el.focus) el.focus(); return false; }
  const i = ofPath.lastIndexOf('/'); switchTo({ name: ofPath.slice(i + 1), parent: ofPath.slice(0, i) }); if (this._pjBtnEl && this._pjBtnEl.focus) this._pjBtnEl.focus(); return true; };
const dirRows = (pick, kindsOnly) => PJ_PICK.map((dir) => ({ dir, pick: () => pick(dir), kids: Object.keys(fsOf(dir)).sort().filter((n) => !kindsOnly || true).map((n) => { const kd = fsOf(dir)[n];
  return { name: n + '/', what: kd === 'project' ? 'project.json' : kd === 'empty' ? 'empty' : '', pick: () => pick(dir + '/' + n), tour: 'fs-' + n }; }) }));
const ROUTES = [['', 'Later'], ['local', 'This computer'], ['cluster', 'The HPC']];
// ---- the Summary step's window (V16.4)
const sumBatches = [{ label: 'All', on: sum.batches == null, tour: 'sum-b-all', pick: () => setSum({ batches: null }) }].concat(labelsR.map((l) => ({ label: l, on: sumB.indexOf(l) >= 0, tour: 'sum-b-' + l,
  pick: () => { const cur = sum.batches == null ? labelsR.slice() : sum.batches.slice(), j = cur.indexOf(l); if (j >= 0) cur.splice(j, 1); else cur.push(l); setSum({ batches: cur.length === labelsR.length ? null : cur }); } })))
  .map((q) => Object.assign(q, { pressed: q.on ? 'true' : 'false', fill: q.on ? 'var(--accent)' : 'transparent', fg: q.on ? 'var(--on-accent)' : 'var(--ink)' }));
const sumShow = [['pooled', 'Pooled'], ['side', 'Side by side'], ['both', 'Both']].map((q) => ({ label: q[1], checked: sum.show === q[0] ? 'true' : 'false', tour: 'sum-show-' + q[0],
  fill: sum.show === q[0] ? 'var(--accent)' : 'transparent', fg: sum.show === q[0] ? 'var(--on-accent)' : 'var(--ink)', pick: () => setSum({ show: q[0] }) }));
const kindOk = (kk) => kk === 'cfg' ? true : kk === 'proc' ? loaded.recs && inWfK('proc') : kk === 'diag' ? modelReady : modelReady && procReady;
const sumRows = KINDS.map((q) => { const on = !!sum.contents[q[0]] && kindOk(q[0]); return { key: q[0], label: q[1], on, checked: on ? 'true' : 'false', ok: kindOk(q[0]), dis: kindOk(q[0]) ? 'false' : 'true',
  o: kindOk(q[0]) ? 1 : 0.5, tip: kindOk(q[0]) ? q[1] : q[1] + ': not computed yet', tour: 'sum-c-' + q[0], fill: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)',
  toggle: () => { if (!kindOk(q[0])) return; const c2 = Object.assign({}, sum.contents); c2[q[0]] = !c2[q[0]]; setSum({ contents: c2 }); } }; });
const setTabs = sets.map((q, i) => ({ label: q.name, sel: i === setI ? 'true' : 'false', fill: i === setI ? 'var(--surface)' : 'transparent', bd: i === setI ? 'var(--accent)' : 'var(--line)',
  tour: 'set-tab-' + i, pick: () => this.setState({ setI: i, setNameV: null, saved: null }) }));
const nameV = s.setNameV == null ? (curSet ? curSet.name : '') : s.setNameV, nameErr = curSet ? setNameBad(setI, nameV) : '';
const setEd = curSet ? {
  name: nameV, nameErr, nameErrOn: !!nameErr,
  nameIn: (ev) => { const v = ev && ev.target ? ev.target.value : ''; const e = setNameBad(setI, v); if (!e) { setUpd(setI, { name: v }); this.setState({ setNameV: null }); } else this.setState({ setNameV: v }); },
  batches: labelsR.map((l) => { const on = curSet.batches.indexOf(l) >= 0; return { label: l, pressed: on ? 'true' : 'false', fill: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', tour: 'set-b-' + l,
    pick: () => { const b = curSet.batches.slice(), j = b.indexOf(l); if (j >= 0) b.splice(j, 1); else b.push(l); setUpd(setI, { batches: labelsR.filter((x) => b.indexOf(x) >= 0) }); } }; }),
  contents: KINDS.filter((q) => q[0] !== 'cfg').map((q) => { const on = !!curSet.contents[q[0]]; return { label: q[1], pressed: on ? 'true' : 'false', fill: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', tour: 'set-c-' + q[0],
    pick: () => { const c2 = Object.assign({}, curSet.contents); c2[q[0]] = !c2[q[0]]; setUpd(setI, { contents: c2 }); } }; }),
  formats: ['fig', 'tab', 'arr'].map((g) => ({ label: FMTN[g], key: 'export.sets[].formats.' + ({ fig: 'figures', tab: 'tables', arr: 'arrays' })[g], opts: FMT[g].map((o) => ({ label: o[1], checked: curSet.fmt[g] === o[0] ? 'true' : 'false',
    fill: curSet.fmt[g] === o[0] ? 'var(--accent)' : 'transparent', fg: curSet.fmt[g] === o[0] ? 'var(--on-accent)' : 'var(--ink)', tour: 'set-f-' + o[0],
    pick: () => setUpd(setI, { fmt: Object.assign({}, curSet.fmt, { [g]: o[0] }) }) })) })),
  withCfg: curSet.withCfg ? 'true' : 'false', withPf: curSet.withPf ? 'true' : 'false', cfgFill: curSet.withCfg ? 'var(--accent)' : 'transparent', pfFill: curSet.withPf ? 'var(--accent)' : 'transparent',
  cfgFg: curSet.withCfg ? 'var(--on-accent)' : 'var(--ink)', pfFg: curSet.withPf ? 'var(--on-accent)' : 'var(--ink)',
  toggleCfg: () => setUpd(setI, { withCfg: !curSet.withCfg }), togglePf: () => setUpd(setI, { withPf: !curSet.withPf }),
  destIn: curSet.dest == null, destOut: curSet.dest != null, destInC: curSet.dest == null ? 'true' : 'false', destOutC: curSet.dest != null ? 'true' : 'false',
  destInFill: curSet.dest == null ? 'var(--accent)' : 'transparent', destOutFill: curSet.dest != null ? 'var(--accent)' : 'transparent',
  destDefault: projDir + '/exports/' + curSet.name + '/', destPath: curSet.dest || '',
  pickIn: () => setUpd(setI, { dest: null }), pickOut: () => setUpd(setI, { dest: curSet.dest || '/home/you/Desktop/' + curSet.name }),
  destPathIn: (ev) => setUpd(setI, { dest: ev && ev.target ? ev.target.value : '' }), destErr: curSet.dest != null ? badPath(curSet.dest, 'Destination') : '',
  tree: treeOf(curSet), empty: !curSet.batches.length && !['proc', 'post', 'emb', 'diag'].some((kk) => curSet.contents[kk]) && !curSet.withCfg && !curSet.withPf,
  saved: s.saved === curSet.name, saveLabel: s.saved === curSet.name ? 'Saved' : 'Save',
  save: () => { if (nameErr || (curSet.dest != null && badPath(curSet.dest, 'Destination'))) return; this.setState({ saved: curSet.name }); },
  remove: () => { const a = ((this.state || {}).sets || SET0).slice(); a.splice(setI, 1); this.setState({ sets: a, setI: Math.max(0, setI - 1), setNameV: null, saved: null }); } } : null;
const addSet = () => { const a = ((this.state || {}).sets || SET0).slice(); let n = a.length + 1; while (a.some((q) => q.name === 'set_' + n)) n++;
  a.push({ name: 'set_' + n, batches: labelsR.slice(), contents: { proc: true, diag: true, post: true, emb: true, cfg: true }, fmt: { fig: 'png', tab: 'csv', arr: 'npz' }, withCfg: true, withPf: false, dest: null });
  this.setState({ sets: a, setI: a.length - 1, setNameV: null, saved: null }); };
// ---- the project folder's layout (V16.5), shown as a tree in the Project file panel; every folder name a proposal
const PTREE = [['project.json', 'this file: the project, its sources, its steps'], ['config/', 'the configuration files'], ['processed/<label>/', 'the preprocessed traces of each batch'],
  ['analysis/<label>/', 'the analyses of each batch'], ['results/', 'network diagnostics, posteriors, embeddings'], ['exports/', 'the export sets'], ['jobs/', 'the job files for the HPC'], ['logs/', 'the logs of every run']];
// the keys this frame shows and that the pipeline does not read: the frame's table of proposed keys (V16.6)
const PROPOSED = ['project.name', 'project.folder', 'data.recordings[]', 'data.simulations[]', 'data.model', 'run.route', 'summary.batches', 'summary.show', 'summary.contents',
  'export.sets[]', 'export.sets[].name', 'export.sets[].batches', 'export.sets[].contents', 'export.sets[].formats.figures', 'export.sets[].formats.tables', 'export.sets[].formats.arrays',
  'export.sets[].with_config', 'export.sets[].with_project_file', 'export.sets[].destination'];
this._proposed = PROPOSED;
// the small explanations of this page's own controls (D-242: behind an information button, only with Explanations on)
const INFO = { sources: 'A source is a folder (or a file) of recordings or simulations, read where it is and never copied. Its label names the batch everywhere after: '
    + 'the counts, the Summary, the folders of what is saved. A label is unique in the project.',
  summary: 'Pooled: the batches together, as one. Side by side: one column per label. The contents are the kinds of result the project holds.',
  export: 'An export set is a named selection: its batches, its contents, the formats, and where it is written. By default inside the project’s folder, under exports/.',
  project: 'A project is a name and a folder. Every file the tool makes on this computer is written inside that folder: the project file, the configuration, the processed '
    + 'traces, every analysis and result, the exports, the logs and the job files. The recordings, the simulations and the model are read where they are.' };
const infoBtn = (id) => ({ id: 'info-' + id, on: xpOn, open: s.inf === id, exp: s.inf === id ? 'true' : 'false', text: INFO[id], toggle: () => this.setState({ inf: (this.state || {}).inf === id ? null : id }) });
const out = {
  // the first page (the logo alone) and the interface
  // the opening (D-249, V18.10): its overlay until the page is in use; the page mounted from its fade's start
  splashOn: !s.entered, skipVis: s.seqPage ? 'hidden' : 'visible', appOn: !!(s.entered || s.seqPage), pageO: s.entered ? 1 : (s.pageU || 0), pagePE: s.entered || (s.pageU || 0) > 0.5 ? 'auto' : 'none',
  setLogo: this._setLogoFn(), setWord: this._setWordFn(), skip: (ev) => { if (ev && ev.stopPropagation) ev.stopPropagation(); this._enter(); },
  kitCommit: KIT_COMMIT_V, setKitBar: this._setKitBarFn(), setKitTours: this._setKitToursFn(),
  replay: () => this._replay(),
  // the explanations (shared/explain_rt.js explainFor at the current layer) in the inspector
  ex: this._exAll(), exOn: !!s.ex, exX: s.ex ? '0%' : '108%', exVis: s.ex ? 'visible' : 'hidden', exO: s.ex ? 1 : 0, exHidden: s.ex ? 'false' : 'true', closeEx: () => this.setState({ ex: null }),
  exName: exv.name, exNameSegs: this._segs(exv.name), exNamePlain: this._plain(exv.name), exUnit: exv.unit ? 'unit: ' + exv.unit : '', exLayer: layer.charAt(0).toUpperCase() + layer.slice(1) + ' level of detail',
  exSecs: exv.sections.map((q) => ({ label: q.label, segs: this._segs(q.text) })),
  // the folders and the model file (named in the steps that use them), the optional project file and its panel
  fileModel, modelFileOn: archLoaded, simFileOn: stage === 'sim',
  pfile, pfileOff: !pfile, pfileChecked: pfile ? 'true' : 'false', pfileKnob: pfile ? '18px' : '2px', pfileTrack: pfile ? 'var(--accent)' : 'transparent',
  pfileLabel: pfile ? 'yes' : 'no', togglePfile: () => this.setState({ pfile: !pfile }), exCfg: this._ex('config_file'),
  listNote: (syn ? 'What the tool would list: the synthetic project’s folder layout, as its bank builder writes it (illustrative listing).' : 'What the tool would list (illustrative listing).')
    + (lvlR >= 2 ? ' Listing a folder in the tool is proposed, not built.' : ''),
  pfParts, pfCount, pfX: s.pf ? '0%' : '108%', pfVis: s.pf ? 'visible' : 'hidden', pfO: s.pf ? 1 : 0, pfHidden: s.pf ? 'false' : 'true', pfPressed: s.pf ? 'true' : 'false',
  togglePf: () => this.setState({ pf: !s.pf, tourList: false, setOpen: false, ex: null }), closePf: () => this.setState({ pf: false }),
  // the Run step
  dRoute: d('route', 'flex'), oRoute: pos('route'), routeLocal: route === 'local', routeCluster: route === 'cluster', routeNone: !route, exRoute: this._ex('run_route'),
  routes: [['local', 'This computer', 'the tool runs every step here and shows its progress'], ['cluster', 'The HPC', 'a cluster with the package installed: the tool writes the project file']]
    .map((q) => ({ label: q[1], desc: q[2], mark: route === q[0] ? 'var(--accent)' : 'transparent', pressed: route === q[0] ? 'true' : 'false', tour: 'route-' + q[0],
      pick: () => this.setState({ route: q[0] }) })),
  rsItems, rpOn: rpv.on, rpText: rpv.text, setRunStep: this._setRunStepFn(),
  rsAll: !!(rsDone.smoke && rsDone.dry && rsDone.full),
  localNote: lvlR >= 2 ? 'Running the steps on this computer through the tool is proposed: today the sequencer submits to a PBS cluster only. The progress here is simulated; nothing runs.'
    : 'The progress here is simulated; nothing runs.',
  clRows, clFolders, clProbs: clProbs.map((t) => ({ t })), clProbHead: typeof kitProblemsHead === 'function' ? kitProblemsHead(clProbs.map(() => ({ severity: 'refuse' }))).head : 'Problems ' + clProbs.length, clOk: !clProbs.length, clBad: clProbs.length > 0, clJson, clStages, copy, copyLabel: s.copied ? 'Copied' : 'Copy',
  copyDis: clProbs.length ? 'true' : 'false', copyO: clProbs.length ? 0.45 : 1,
  clNote: syn ? 'Values of the synthetic project’s configuration; the paths are illustrative.' : 'Illustrative values and paths.',
  // Processing: the folder's recordings, one selected at a time
  recs: recNames.map((n, i) => ({ label: n, mark: i === recSel ? 'var(--accent)' : 'transparent', pressed: i === recSel ? 'true' : 'false', weight: i === recSel ? 600 : 400,
    pick: () => this.setState({ recSel: i }) })), exRec: this._ex('selected_recording'), recNow: recNames[recSel],
  prepSetup: !modelWf, prepLoaded: modelWf,
  // the viewer's own settings
  exDraws: this._ex('n_post_draws'), exSpan: this._ex('recording_span'), exExcl: this._ex('excluded_electrodes'),
  exclText: excl.length ? excl.map((e) => e + 1).join(', ') : 'none', exclude: () => { const x = ((this.state || {}).excl || []).slice(); if (x.indexOf(sel) < 0) x.push(sel); this.setState({ excl: x }); },
  resetExcl: () => this.setState({ excl: [] }),
  jobEx, srcLabel: SRC.label, srcModel: SRC.model, srcRec: SRC.rec, recTitle: SRC.recTitle, dSyn, dDemo, sv: SRC,
  winBins: nfmt(WIN) + ' bins', introSteps: stageDefs.length + (stageDefs.length === 1 ? ' step. Choose it to open it; it then stays at the top as a dot.' : ' steps. Choose one to open it; the steps then stay at the top as dots.'),
  sources: [['demo', 'Example', 'every name and number a placeholder'], ['synth', SY.label, 'the synthetic project']].map((q) => {
    const on = (q[0] === 'synth') === syn; return { label: q[1], desc: q[2], mark: on ? 'var(--accent)' : 'transparent', weight: on ? 600 : 400,
      pressed: on ? 'true' : 'false', chk: on ? 1 : 0, pick: () => this.setState({ src: q[0] }) }; }),
  dArchLoaded: archLoaded ? 'block' : 'none', dArchSetup: archLoaded ? 'none' : 'block', archExpOn,
  // the search's ranges (read only) where the architecture is searched and trained; the model's values where one is loaded
  rangesOn, valuesOn: !rangesOn, rangeRows, rangesNote, gpRows, trRows,
  fxLine: fxCur ? (fxCur.formula ? this._plain(fxCur.label) + ' = ' + fxCur.formula + ' = ' + fxCur.value : this._plain(fxCur.label) + ' = ' + fxCur.value) : 'Point at a number for its formula and its key.',
  fxKey: fxCur ? 'key: ' + fxCur.key : '', rangesTitle: 'The search’s ranges',
  drawNote: rangesOn ? 'The drawing is one model of the space, illustrative; the model builder shows the smallest and the largest.' : '',
  // the settings menu (V1) and what it switches
  setOpen, setClosed: !setOpen, hdrZ: setOpen || !!s.wfOpen || !!s.pjOpen ? 20 : 'auto',
  wfOpen: !!s.wfOpen, wfExpanded: s.wfOpen ? 'true' : 'false', toggleWf, closeWf, setWfBtn: this._wfBtnFn(), setWfMenu: this._wfMenuFn(), setExpanded: setOpen ? 'true' : 'false', toggleSettings, closeSettings, setLayers, setPalettes,
  xpOn, xpChecked: xpOn ? 'true' : 'false', xpKnob: xpOn ? '18px' : '2px', xpTrack: xpOn ? 'var(--accent)' : 'transparent', xpLabel: xpOn ? 'On' : 'Off', toggleXp,
  motionOn, motionChecked: motionOn ? 'true' : 'false', motionKnob: motionOn ? '18px' : '2px', motionTrack: motionOn ? 'var(--accent)' : 'transparent',
  motionLabel: motionOn ? 'On' : 'Off', toggleMotion, toggleXpDot: xpOn ? 'var(--on-accent)' : 'var(--ink)', toggleMotionDot: motionOn ? 'var(--on-accent)' : 'var(--ink)',
  togglePfileDot: pfile ? 'var(--on-accent)' : 'var(--ink)', setGear: this._gearFn(), setMenuEl: this._menuFn(),
  playDis: motionOn ? 'false' : 'true', playO: motionOn ? 1 : 0.45,
  // the steps' states (V3.1)
  flow: flowNodes, stLegend, stCount, geo: GEO, siOn, siOff: !siOn, siLine: siOn && !twoRows, siRow: siOn && twoRows, siOpen,
  siTop: twoRows ? GEO.siTopRow + 'px' : 'calc(100% + ' + GEO.siGapBelow + 'px)', siExpanded: siOpen ? 'true' : 'false', siZ: siOpen ? 19 : 'auto', siBtnO: hovS && big ? 0 : 1, toggleSi, closeSi, setSiBtn: this._siBtnFn(), setSiPanel: this._siPanelFn(), hovSubs, resCards, dResults: d('results', 'flex'), oResults: pos('results'),
  resNote: inWf('run') ? 'The networks are trained by the Run step’s whole chain.' : 'The networks are those of the model file chosen here.', hovOn: !!hovS, hovOff: !hovS, hovStep: hovK ? nameOf(hovK) : '', hovWord: hovS ? hovS.word : '', hovReason: hovS ? hovS.reason : '',
  hovCompact: !!hovS && !big, hovBig: !!hovS && big,
  tourItems, tourData: nm(TOURS.data), toggleTours: () => this.setState({ tourList: !s.tourList, setOpen: false }), closeTours: () => this.setState({ tourList: false }),
  tlX: s.tourList ? '0%' : '108%', tlVis: s.tourList ? 'visible' : 'hidden', tlO: s.tourList ? 1 : 0, tlHidden: s.tourList ? 'false' : 'true', tlPressed: s.tourList ? 'true' : 'false',
  tcD: tv.on ? 'flex' : 'none', tcHidden: tv.on ? 'false' : 'true', tcTitle: tv.title, tcCount: tv.count, tcStep: tv.stepTitle, tcText: tv.text,
  tcWaitD: tv.waiting ? 'block' : 'none', tcDoD: tv.hasAction ? 'block' : 'none', tcBackO: tv.isFirst ? 0.4 : 1, tcNextO: tv.canNext ? 1 : 0.4,
  tcNextDis: tv.canNext ? 'false' : 'true', tcNextLabel: tv.isLast ? 'Finish' : 'Next', tcLayer: layer.charAt(0).toUpperCase() + layer.slice(1), tcMiss: tv.on && layer === 'author' && !!s.ringMiss ? 'Target not found: ' + s.ringMiss : '', tcMissOn: tv.on && layer === 'author' && !!s.ringMiss,
  tcDo: () => { const st = tourStep(TOURS, (this.state || {}).tour); if (st && st.action && this._tourDo[st.action]) this._tourDo[st.action](); },
  tcNext: () => { const st0 = (this.state || {}).tour, st = tourStep(TOURS, st0); if (!st) return;
    if (st.expect && !this._tourOk[st.expect](this.state || {})) return; const nx = tourNext(TOURS, st0); this.setState({ tour: nx }); },
  tcBack: () => { const st0 = (this.state || {}).tour; if (st0) this.setState({ tour: tourPrev(TOURS, st0) }); },
  tcEnd: () => this.setState({ tour: null }),
  cardL: spot === 'bl' || spot === 'tl' ? '20px' : 'auto', cardR: spot === 'br' || spot === 'tr' ? '20px' : 'auto',
  cardT: spot === 'tl' || spot === 'tr' ? '20px' : 'auto', cardB: spot === 'bl' || spot === 'br' ? '20px' : 'auto',
  ringD: ring ? 'block' : 'none', ringL: ring ? ring.l : 0, ringT: ring ? ring.t : 0, ringW: ring ? ring.w : 0, ringH: ring ? ring.h : 0,
  setRoot: this._setRootFn(),
  palClass: 'pal-' + pal + (motionOn ? '' : ' still'), layers, workflows, wfName: wfDef[1], laySteps, layPlaced, layPalette, dropZone, allow,
  layTitle: (ALL.filter((q) => q[0] === ls)[0] || [])[1], layEmpty: lcur.length ? 'none' : 'block', layY: layOpen ? 'none' : 'scale(0.98)',   // closed: shrunk at its top edge, never below the page's end (it was moved 4 % down and made the root clip)
  layO: layOpen ? 1 : 0,
  layPE: layOpen ? 'auto' : 'none', layHidden: layOpen ? 'false' : 'true', openLayout: () => this.setState({ layoutOpen: true, setOpen: false, layStage: big ? ls : stage }),
  closeLayout: () => this.setState({ layoutOpen: false, dragKey: null }), resetLay: () => { const o = Object.assign({}, lay); delete o[ls]; this.setState({ lay: o }); },
  icoMenu: ICON.settings, dProc: d('proc', 'flex'), oProc: pos('proc'), dArch: d('arch', 'flex'), oArch: pos('arch'),
  hpRows, encBars, zDots, encStages, flowTiles, partItems, crumbs, partsTitle, partsNote, shortcut, dShort: shortcut ? 'block' : 'none',
  encSummary: nBlocks + ' blocks · ' + nSt + ' stages', flowSummary: hp.K + ' transforms', zText: 'z · ' + hp.E, stemH: hOf(W0).toFixed(0),
  tO: scTop.o, tS: scTop.sc, tPE: scTop.pe, tOr: topOrigin, eO: scEnc.o, eS: scEnc.sc, ePE: scEnc.pe, eOr: encOrigin,
  fO: scFlow.o, fS: scFlow.sc, fPE: scFlow.pe, fOr: flowOrigin, pO: scParts.o, pS: scParts.sc, pPE: scParts.pe,
  goEnc: goP(['enc']), goFlow: goP(['flow']), goStem: goP(['enc', 'stem']), goHead: goP(['enc', 'head']), goUp: goP(apath.slice(0, comp ? apath.length : Math.max(0, apath.length === 3 ? 1 : apath.length - 1))),
  archParamOn: !!s.archEx, archPartOn: !s.archEx, archSecs: s.archEx ? explainFor(XDB, s.archEx, layer).sections.map((q) => ({ label: q.label, segs: this._segs(q.text) })) : [],
  dUp: adepth > 0 ? 'block' : 'none', infoTitle: s.archEx ? explainFor(XDB, s.archEx, layer).name : dsc[0], infoSegs: this._segs(s.archEx ? explainFor(XDB, s.archEx, layer).name : dsc[0]), infoPlain: this._plain(s.archEx ? explainFor(XDB, s.archEx, layer).name : dsc[0]), infoWhat: dsc[1], infoHere: dsc[2], infoWhy: dsc[3], dHere: dsc[2] ? 'block' : 'none', dWhy: dsc[3] ? 'block' : 'none',
  headText: '→ ' + hp.E + ' numbers', stemText: W0 + ' ch · len ' + L0, layerName: layer.charAt(0).toUpperCase() + layer.slice(1), dJob: d('job', 'flex'), jobTitle: big ? '' : (stageDefs[idx] || [])[1], jobText,
  oRight: pos('raster'), oRow: pos('raster'), oModel: pos('model'), oRun: pos('run'),
  oResult: pos('result'), oWindows: pos('windows'), oExpert: pos('expert'), oAuthor: pos('author'), oSummary: pos('summary'), oJob: pos('job'),
  dRaster: d('raster', 'block'),
  dRun: d('run', 'flex'), dResult: d('result', 'block'), dWindows: d('windows', 'flex'), dExpert: d('expert', 'flex'),
  dAuthor: d('author', 'flex'), dModel: d('model', 'flex'),
  dSummary: d('summary', 'flex'), dRight: shown('raster') ? 'flex' : 'none',
  dInspect: shown('raster') ? 'flex' : 'none', dIntro: big ? 'block' : 'none', stepUi, flowPad: big ? GEO.padTop + 'px 40px ' + GEO.padBot + 'px' : '4px 40px', flowMinH: big ? 'calc(100vh - 62px)' : '0', flowBorder: big ? 'none' : '1px solid var(--line)',
  flowGap: big ? '0 2px' : '2px', stateH: big ? GEO.stateH + 'px' : '0px', nodeGap: big ? GEO.nodeGap + 'px' : '8px', mainPad: big ? '0 40px' : '32px 40px 48px',
  flowAlign: big ? 'flex-start' : 'center', stageTitle: big ? '' : (idx + 1) + ' of ' + stageDefs.length + ' \u00b7 ' + stageDefs[idx][1],
  home: go('flow'), prev: go(stageDefs[Math.max(0, idx - 1)][0]), next: go(stageDefs[Math.min(stageDefs.length - 1, Math.max(0, idx) + (big ? 0 : 1))][0]),
  electrodes, stats, thumbX, legendTitle, legendMax, palettes,
  selTitle: 'Electrode ' + (sel + 1), selText, train, bars, ticks,
  rasterLeft: (-100 * v0 / vw).toFixed(3), rasterWidth: (100 * T / vw).toFixed(3),
  selLeft: (100 * s0 / T).toFixed(3), selWidth: (100 * (s1 - s0) / T).toFixed(3), selO: (hasSel || this._drag) ? 1 : 0,
  curLeft: (100 * t / T).toFixed(3), rowTop: (100 * sel / 64).toFixed(3),
  down, move, up, leave, zoomIn: zoom(0.5), zoomOut: zoom(2), zoomSel, fit, togglePlay,
  setRasterEl: this._wheelRef('raster'), setSingleEl: this._wheelRef('single'), setProbeEl: this._wheelRef('probe'),
  pzK: s.pzK || 1, pzX: (100 * (s.pzX || 0)).toFixed(3), pzY: (100 * (s.pzY || 0)).toFixed(3), probeFit: () => this.setState({ pzK: 1, pzX: 0, pzY: 0 }),
  playLabel: s.playing ? 'Pause' : 'Play', timeText: f1(t) + ' s', slower, faster, speedText: speeds[si] + '\u00d7',
  spanText: syn ? 'cohort ' + coh.name + ': ' + coh.wells + ' wells, ' + coh.per_well + ' windows of ' + SY.T_win + ' s each'
    : hasSel ? f1(s0) + ' s to ' + f1(s1) + ' s' : 'the whole recording, 0 to ' + Math.round(T) + ' s',
  windowsText: nWin + ' windows', spanHint: syn ? 'every window of the cohort; a span on the illustrative raster does not apply' : 'drag on the raster to change the span',
  run, resO: s.ran ? 1 : 0, resY: s.ran ? 0 : 14, hintO: s.ran || running ? 0 : 1, runLabel: running ? STN.running : 'Run',
  dProg: shown('run') && prog != null ? 'flex' : 'none', dProgStd: lvl >= 1 ? 'flex' : 'none', dProgExp: lvl >= 2 ? 'block' : 'none',
  progText, progEta, progW: (100 * pf).toFixed(1), progStages, progCount, progDetail, topO: running ? 1 : 0,
  cfgItems, dCfgBtn: !big && cfgList.length ? 'block' : 'none', openCfg: () => this.setState({ cfg: true, info: null }),
  closeCfg: () => this.setState({ cfg: false, info: null }), cfgY: cfgOpen ? '0%' : '-112%', cfgO: cfgOpen ? 1 : 0, cfgPE: cfgOpen ? 'auto' : 'none',
  cfgTitle: big ? '' : stageDefs[idx][1] + ' settings', cfgHidden: cfgOpen ? 'false' : 'true',
  // D-242 (V16.5): the project control, its menu, the dialogs, no project
  projOn: !noProj, noProj, projName: proj ? proj.name : 'No project', projDir: projDir ? projDir + '/' : '', pfPath: projDir + '/project.json',
  pjOpen: !!s.pjOpen, wfMenuR: '460px', pjExpanded: s.pjOpen ? 'true' : 'false', togglePj, closePj, setPjBtn: this._pjBtnFn(), setPjMenu: this._pjMenuFn(),
  recentRows: recent.map((q, i) => ({ name: q.name, dir: pjDir(q) + '/', pick: () => switchTo(q), tour: 'recent-' + i })), recentOn: recent.length > 0,
  openNew: () => openNew(false), openOpen, closeProject, closeProjOn: !noProj,
  dlgOn: !!s.dlg, dlgNew: s.dlg === 'new', dlgOpen: s.dlg === 'open', setDlg: this._dlgFn(), dlgClose: () => this._dlgClose(),
  nfName: nf.name || '', nfParent: nf.parent || '', nfFile: nfFile, nfFilePath: nf.fromFile || '', nfModel: nf.model || '',
  nfNameIn: (ev) => nfSet({ name: ev && ev.target ? ev.target.value : '' }), nfParentIn: (ev) => nfSet({ parent: ev && ev.target ? ev.target.value : '' }),
  nfFileIn: (ev) => nfSet({ fromFile: ev && ev.target ? ev.target.value : '' }), nfModelIn: (ev) => nfSet({ model: ev && ev.target ? ev.target.value : '' }),
  nfNameErr: nfShow('pn-name'), nfNameErrOn: !!nfShow('pn-name'), nfPathErr: nfShow('pn-path'), nfPathErrOn: !!nfShow('pn-path'), nfFileErr: nfShow('pn-file'), nfFileErrOn: !!nfShow('pn-file'),
  nfNameInv: nfShow('pn-name') ? 'true' : 'false', nfPathInv: nfShow('pn-path') ? 'true' : 'false', nfFileInv: nfShow('pn-file') ? 'true' : 'false',
  nfWill: !badName(nf.name, 'n') && !badPath(nf.parent, 'p') ? String(nf.parent).trim().replace(/\/+$/, '') + '/' + nf.name + '/' : '—',
  nfOk: !nfErrs.length, nfDis: nfErrs.length ? 'true' : 'false', createO: nfErrs.length ? 0.45 : 1, createGo,
  nfFirst: nf.tried && nfErrs.length ? nfErrs[0][1] : '', nfFirstOn: !!(nf.tried && nfErrs.length), nfTarget,
  nfDirs: dirRows((d2) => { const st = this.state || {}; if (PJ_PICK.indexOf(d2) >= 0) nfSet({ parent: d2 }); else { const i = d2.lastIndexOf('/'); nfSet({ parent: d2.slice(0, i) }); } }),
  nfRoutes: ROUTES.map((q) => ({ label: q[1], checked: (nf.route || '') === q[0] ? 'true' : 'false', fill: (nf.route || '') === q[0] ? 'var(--accent)' : 'transparent', fg: (nf.route || '') === q[0] ? 'var(--on-accent)' : 'var(--ink)',
    tour: 'pn-route-' + (q[0] || 'later'), pick: () => nfSet({ route: q[0] || null }) })),
  srcNR: srcView('nrecs'), srcNS: srcView('nsims'), authorOn: layer === 'author',
  ofPath: of.path || '', ofPathIn: (ev) => this.setState({ of: Object.assign({}, (this.state || {}).of || {}, { path: ev && ev.target ? ev.target.value : '', tried: false }) }),
  ofErr: (of.tried || String(of.path || '').length > 0) ? ofErr : '', ofErrOn: !!((of.tried || String(of.path || '').length > 0) && ofErr), ofInv: (of.tried || String(of.path || '').length > 0) && ofErr ? 'true' : 'false',
  ofNoPf: !!ofPath && !badPath(of.path, 'p') && ofKind !== 'project', ofDis: ofErr ? 'true' : 'false', openO: ofErr ? 0.45 : 1, openGo, fromFile: () => openNew(true),
  ofDirs: dirRows((d2) => this.setState({ of: { path: d2, tried: false } })),
  // V16.3: the sources
  setPageBg: this._bgFn(), bgStub: Waves.stub ? 'true' : 'false', bgD: Waves.stub ? 'none' : 'block',
  srcRecs, srcSims, sameLine: 'All sources are processed with the same settings.',
  // V16.4: the Summary
  sumBatches, sumShow, sumRows, setTabs, setEd, setOn: !!setEd, setNone: !setEd, addSet, setCount: sets.length + (sets.length === 1 ? ' set' : ' sets'),
  // V16.5: the project folder
  ptree: PTREE.map((q) => ({ name: q[0], what: q[1] })), plabels: labelsR.length ? labelsR.join(', ') : 'none yet', proposedRows: PROPOSED.map((k) => ({ k })), lvlKeys: lvlR >= 2,
  infoSrc: infoBtn('sources'), infoSum: infoBtn('summary'), infoExp: infoBtn('export'), infoPj: infoBtn('project'),
  subTable: SUBTAB.map((q) => ({ step: q[0], sub: q[1], icon: ICON[q[2]] })),
};
this._last = out;
return out;
}
}
'''


TOUR_METHODS = r'''
// ---- the tutorials (D-202's engine, shared/tour_rt.js): actions (_tourDo) and predicates on the state (_tourOk)
_tourMaps() {
if (this._tourDo) return;
const T = this._T, S = () => this.state || {}, L = () => this._last || {};
const stopRuns = () => { [['_timer', 'clearInterval'], ['_run', 'clearInterval'], ['_rsT', 'clearInterval']].forEach((q) => { if (this[q[0]]) { clearInterval(this[q[0]]); this[q[0]] = null; } }); };
// where each tour starts: the synthetic tutorial data, a layer, a workflow, a step; menus, panels and windows closed
const SET = { start: { layer: 'guided', wf: 'infer', stage: 'flow', hov: null, loaded: null, srcs: null, ran: false, prog: null, rsDone: {}, clDone: {}, pfile: false, proj: undefined },
  // D-242 (V16.5): the projects' tour starts with the example project open and its two recent ones
  projects: { layer: 'guided', wf: 'infer', stage: 'flow', hov: null, proj: undefined, recent: null, srcs: null, loaded: null },
  proc: { layer: 'guided', wf: 'infer', stage: 'proc', loaded: {}, srcs: { recs: [], sims: [] }, recSel: 0, pfile: false, xp: true },
  jobs: { layer: 'guided', wf: 'full', stage: 'sim', loaded: {}, srcs: { recs: null, sims: [] } },
  summary: { layer: 'guided', wf: 'infer', stage: 'summary', loaded: null, srcs: null, sum: null, sets: null, setI: 0, saved: null, xp: true },
  arch: { layer: 'guided', wf: 'full', stage: 'arch', hp: null, path: null, comp: null, archEx: null, xp: true },
  runlocal: { layer: 'guided', wf: 'full', stage: 'run', route: null, rsDone: {}, rsRun: null, clDone: {} },
  runcluster: { layer: 'guided', wf: 'full', stage: 'run', route: null, cl: null, clDone: {}, rsDone: {}, copied: false },
  results: { layer: 'guided', wf: 'infer', stage: 'results', loaded: {}, srcs: null }, settings: { layer: 'guided', wf: 'infer', stage: 'flow', xp: true, motion: true },
  layouts: { layer: 'guided', wf: 'full', stage: 'flow', lay: null, layStage: null, setOpen: true } };
const norm = (x) => x == null || (typeof x === 'object' && Object.keys(x).length === 0) ? null : JSON.stringify(x);
const ready = (id) => (s) => s.src === 'synth' && !!s.entered && !s.cfg && !s.layoutOpen && !s.tourList && !s.playing && !s.ex && !s.pf && !s.wfOpen && !s.pjOpen && !s.dlg && !!s.setOpen === !!SET[id].setOpen
  && Object.keys(SET[id]).every((k) => k === 'setOpen' || norm(s[k]) === norm(SET[id][k]));
const setup = (id) => () => { stopRuns(); const st = S();
  this.setState(Object.assign({ src: 'synth', entered: true, setOpen: false, wfOpen: false, siOpen: false, pjOpen: false, dlg: null, nf: null, of: null, addSrc: null, srcErr: null, ren: null, inf: null,
    fx: null, cfg: false, info: null, layoutOpen: false, tourList: false, playing: false, ex: null, pf: false,
    tMark: { pal: st.pal || this.props.palette || 'forest' } }, SET[id])); };
const lay = (s) => ((s.lay || {}).run) || null;
const DO = {}, OK = {};
Object.keys(SET).forEach((id) => { DO['setup_' + id] = setup(id); OK['ready_' + id] = ready(id); });
const stage = (k) => { DO['go_' + k] = () => this.setState({ stage: k, cfg: false, info: null, hov: null, seen: Object.assign({}, S().seen || {}, { [k]: true }) }); OK['at_' + k] = (s) => s.stage === k; };
['proc', 'sim', 'results', 'flow', 'summary', 'arch'].forEach(stage);
const layer = (k) => { DO['layer_' + k] = () => this.setState({ layer: k, lay: {}, setOpen: false });
  OK['layer_' + k] = (s) => s.layer === k && !s.setOpen; DO['menuLayer_' + k] = () => this.setState({ layer: k, lay: {} }); OK['menuLayer_' + k] = (s) => s.layer === k; };
['standard', 'expert', 'author'].forEach(layer);
// the explanations: one action and one predicate per id of the groups "run" and "viewer"
['run', 'viewer'].forEach((g) => (EXIDS[g] || []).forEach((id) => { DO['ex_' + id] = this._ex(id); OK['ex_' + id] = (s) => s.ex === id; }));
const rsI = (k) => (L().rsItems || []).filter((q) => q.tour === 'rs-' + k)[0];
const rsFinish = (k) => () => { if (this._rsT) { clearInterval(this._rsT); this._rsT = null; } const st = S(), dn = Object.assign({}, st.rsDone || {});
  if (st.rsRun && st.rsRun.key === k) { dn[k] = true; this.setState({ rsRun: null, rsDone: dn }); } };
['smoke', 'dry', 'full'].forEach((k) => { DO['start_' + k] = () => { const it = rsI(k); if (it) it.start(); }; DO['finish_' + k] = rsFinish(k);
  OK['started_' + k] = (s) => !!(s.rsRun && s.rsRun.key === k) || !!(s.rsDone || {})[k]; OK['passed_' + k] = (s) => !!(s.rsDone || {})[k];
  DO['mark_' + k] = () => { const it = (L().clStages || []).filter((q) => q.tour === 'cs-' + k)[0]; if (it) it.mark2(); }; OK['marked_' + k] = (s) => !!(s.clDone || {})[k]; });
const named = (k) => () => { const o = Object.assign({}, S().loaded || {}); o[k] = true; this.setState({ loaded: o }); };
const placed = (k) => (L().layPlaced || []).filter((q) => q.label === 'Progress of the job')[0];
// D-242: the projects, the sources, the Summary
const srcOps = () => this._srcOps, picks = (k) => ((L()[k === 'recs' ? 'srcRecs' : 'srcSims'] || {}).picks || []);
const addPick = (k, j) => { const pk = picks(k)[j]; if (pk) srcOps().add(k, pk.path, pk.name); };
const rl = (s) => ((s.srcs || {}).recs || []);
Object.assign(DO, {
  openPj: () => this.setState({ pjOpen: true, setOpen: false, wfOpen: false, siOpen: false, tourList: false, pf: false, ex: null }),
  newPj: () => L().openNew(), nfName: () => this.setState({ nf: Object.assign({}, S().nf || {}, { name: 'slices_2026' }) }),
  nfPath: () => this.setState({ nf: Object.assign({}, S().nf || {}, { parent: '/home/you/sbi-projects' }) }), createPj: () => L().createGo(),
  openPjDlg: () => L().openOpen(), ofScratch: () => this.setState({ of: { path: '/home/you/sbi-projects/scratch', tried: false } }), closeDlg: () => this._dlgClose(),
  closeProj: () => L().closeProject(), pickRecent: () => { const r = L().recentRows || []; const q = r.filter((x) => x.name === 'cortical' || x.name === 'synth')[0] || r[0]; if (q) q.pick(); },
  addRec0: () => addPick('recs', 0), addRec1: () => addPick('recs', 1), renameRec: () => srcOps().rename('recs', 0, 'R0'), dupRec: () => srcOps().rename('recs', 1, 'R0'),
  addSim0: () => addPick('sims', 0),
  sumBatch: () => { const b = (L().sumBatches || [])[2]; if (b) b.pick(); }, sumBoth: () => { const b = (L().sumShow || [])[2]; if (b) b.pick(); },
  destOut: () => { const e = L().setEd; if (e) e.pickOut(); },
  next: () => L().next(), pickModel: named('model'), pickRecs: named('recs'), pickSims: named('sims'), pfileOn: () => this.setState({ pfile: true }),
  openPf: () => this.setState({ pf: true, tourList: false, setOpen: false, ex: null }), closePf: () => this.setState({ pf: false }), closeEx: () => this.setState({ ex: null }),
  hovResults: () => this.setState({ hov: 'results' }), wfDiagRes: () => this.setState({ wf: 'diag', stage: 'results', hov: null }), span: () => this.setState({ a: 20, b: 32 }),
  zoomSel: () => L().zoomSel(), play: () => { if (!S().playing) L().togglePlay(); }, pause: () => { if (S().playing) L().togglePlay(); },
  faster: () => L().faster(), fit: () => L().fit(), openCfg: () => this.setState({ cfg: true, info: null }), info0: () => this.setState({ info: 0 }),
  info4: () => this.setState({ info: 4 }), closeCfg: () => this.setState({ cfg: false, info: null }),
  pickRec1: () => this.setState({ recSel: 1 }),
  goEnc: () => this.setState({ path: ['enc'], comp: null }), goBlock: () => this.setState({ path: ['enc', 'block', 0], comp: null }),
  goTop: () => this.setState({ path: [], comp: null }), pickRange: () => this.setState({ archEx: 'lr', comp: null }),
  xpOff: () => this.setState({ xp: false, setOpen: false, siOpen: false }), xpOn: () => this.setState({ xp: true, setOpen: false }),
  menuXpOff: () => this.setState({ xp: false }), menuXpOn: () => this.setState({ xp: true }), menuMotionOff: () => L().toggleMotion && S().motion !== false ? L().toggleMotion() : null,
  menuMotionOn: () => this.setState({ motion: true }),
  wfDiag: () => this.setState({ wf: 'diag', stage: 'arch', path: [], comp: null, archEx: null, setOpen: false, hov: null }),
  pickLocal: () => this.setState({ route: 'local' }), pickCluster: () => this.setState({ route: 'cluster' }),
  lowerCores: () => { const o = Object.assign({}, S().cl || {}); o.max_cores = 10; this.setState({ cl: o, copied: false }); },
  restoreCores: () => { const o = Object.assign({}, S().cl || {}); delete o.max_cores; this.setState({ cl: o }); }, copy: () => L().copy(),
  run: () => L().run(), finishRun: () => { if (this._run) { clearInterval(this._run); this._run = null; } this.setState({ prog: 1, ran: true }); },
  openMenu: () => this.setState({ setOpen: true, tourList: false, pf: false, ex: null }), closeMenu: () => this.setState({ setOpen: false }),
  nextPal: () => { const P = ['forest', 'teal', 'rose', 'olive'], cur = S().pal || this.props.palette || 'forest'; this.setState({ pal: P[(P.indexOf(cur) + 1) % 4] }); },
  wfFull: () => this.setState({ wf: 'full', stage: 'flow', cfg: false, info: null, hov: null, wfOpen: false }),
  openWf: () => this.setState({ wfOpen: true, setOpen: false, tourList: false, pf: false, ex: null }), fxTps: () => this.setState({ fx: 'tps' }),
  openLayout: () => L().openLayout(), layRun: () => this.setState({ layStage: 'run' }),
  layAdd: () => { const it = (L().layPalette || []).filter((q) => q.label === 'Progress of the job')[0]; if (it && it.pressed === 'false') it.pick(); },
  layUp: () => { const it = placed(); if (it) it.up(); }, layRemove: () => { const it = placed(); if (it) it.remove(); },
  layReset: () => L().resetLay(), closeLayout: () => L().closeLayout(), openTours: () => this.setState({ tourList: true, setOpen: false }),
});
Object.assign(OK, {
  pjOpen: (s) => !!s.pjOpen, dlgNew: (s) => s.dlg === 'new', nfName: (s) => !!s.nf && s.nf.name === 'slices_2026', nfPath: (s) => !!s.nf && s.nf.parent === '/home/you/sbi-projects',
  created: (s) => !!s.proj && s.proj.name === 'slices_2026' && !s.dlg, dlgOpen: (s) => s.dlg === 'open', ofScratch: (s) => !!s.of && /scratch$/.test(s.of.path || ''),
  dlgClosed: (s) => !s.dlg, noProj: (s) => s.proj === null, projBack: (s) => !!s.proj && !s.pjOpen,
  recs1: (s) => rl(s).length === 1, recs2: (s) => rl(s).length === 2, renamed: (s) => rl(s).length > 0 && rl(s)[0].label === 'R0',
  dupRefused: (s) => !!s.srcErr && s.srcErr.i === 1 && rl(s).length > 1 && rl(s)[1].label !== 'R0', sims1: (s) => (((s.srcs || {}).sims) || []).length === 1,
  sumBatch: (s) => !!s.sum && Array.isArray(s.sum.batches), sumBoth: (s) => !!s.sum && s.sum.show === 'both',
  destOut: (s) => !!s.sets && !!s.sets[0] && s.sets[0].dest != null,
  loadedModel: (s) => !!(s.loaded && s.loaded.model), loadedRecs: (s) => !!(s.loaded && s.loaded.recs), loadedSims: (s) => !!(s.loaded && s.loaded.sims), pfile: (s) => !!s.pfile,
  pfOpen: (s) => !!s.pf, pfClosed: (s) => !s.pf, exClosed: (s) => !s.ex, hovResults: (s) => s.hov === 'results', diagRes: (s) => s.wf === 'diag' && s.stage === 'results',
  span: (s) => s.a != null && s.b != null && Math.abs(s.b - s.a) >= 0.3, zoomed: (s) => (s.v1 == null ? T : s.v1) - (s.v0 || 0) < T - 1e-9,
  playing: (s) => !!s.playing, paused: (s) => s.playing === false, faster: (s) => s.si != null && s.si !== 2,
  whole: (s) => (s.v0 || 0) === 0 && (s.v1 == null || s.v1 === T), cfgOpen: (s) => !!s.cfg, info0: (s) => !!s.cfg && s.info === 0,
  info4: (s) => !!s.cfg && s.info === 4, cfgClosed: (s) => !s.cfg, rec1: (s) => s.recSel === 1,
  inEnc: (s) => (s.path || []).length === 1 && s.path[0] === 'enc', inBlock: (s) => (s.path || []).length === 3, atTop: (s) => !(s.path || []).length,
  pickedRange: (s) => s.archEx === 'lr', xpOff: (s) => s.xp === false && !s.setOpen, xpOn: (s) => s.xp === true && !s.setOpen,
  menuXpOff: (s) => s.xp === false, menuXpOn: (s) => s.xp === true, menuMotionOff: (s) => s.motion === false, menuMotionOn: (s) => s.motion !== false,
  diag: (s) => s.wf === 'diag' && s.stage === 'arch' && !s.setOpen,
  routeLocal: (s) => s.route === 'local', routeCluster: (s) => s.route === 'cluster',
  clBad: (s) => (s.cl || {}).max_cores === 10, clOk: (s) => (s.cl || {}).max_cores == null, copied: (s) => !!s.copied,
  running: (s) => s.prog != null, ran: (s) => !!s.ran, menuOpen: (s) => !!s.setOpen, menuClosed: (s) => !s.setOpen,
  palChanged: (s) => (s.pal || this.props.palette || 'forest') !== ((s.tMark || {}).pal), wfFull: (s) => s.wf === 'full' && !s.wfOpen,
  layoutOpen: (s) => !!s.layoutOpen, layRun: (s) => !!s.layoutOpen && s.layStage === 'run',
  layAdded: (s) => !!lay(s) && lay(s).indexOf('job') >= 0 && lay(s).indexOf('job') === lay(s).length - 1,
  layUp: (s) => !!lay(s) && lay(s).indexOf('job') >= 0 && lay(s).indexOf('job') < lay(s).length - 1,
  layRemoved: (s) => !!lay(s) && lay(s).indexOf('job') < 0, layReset: (s) => !lay(s), layoutClosed: (s) => !s.layoutOpen,
  toursOpen: (s) => !!s.tourList, wfOpen: (s) => !!s.wfOpen, fxTps: (s) => s.fx === 'tps',
});
this._tourDo = DO; this._tourOk = OK;
}
_tourStart(id) { if (this._kitLook && typeof kitTourRunner === 'function') { this.setState({ tourList: false, setOpen: false }); this._kitRunner().start(id); return; }
  this.setState({ tour: { id: id, i: 0 }, tourList: false, setOpen: false }); }
// V19 (D-250, item 3): in the kit look (the root carries data-kit) the tutorials run on the kit's runner (kitTourRunner): its
// ring and coach card, placed by the kit; the steps' actions and predicates are this page's (_tourDo, _tourOk), its texts the
// same, with the display names put in (nm); the page's own coach stays unused
_setKitToursFn() { if (!this._ktF) this._ktF = (el) => { if (!el || el === this._ktEl || typeof kitTourList !== 'function') return; this._ktEl = el; kitTourList(el, this._kitTours(), (id) => this._tourStart(id)); }; return this._ktF; }
_kitTours() { const N = (x) => String(x || '').replace(/@synth@/g, NAMES.presets.synth).replace(/@(A1|A2|A5)@/g, (m, k) => NAMES.arms[k]), TX = (o) => { const r = {}; Object.keys(o || {}).forEach((k) => { r[k] = N(o[k]); }); return r; };
  return Object.assign({}, TOURS, { tours: TOURS.tours.map((q) => Object.assign({}, q, { title: N(q.title), about: N(q.about),
    steps: q.steps.map((st) => Object.assign({}, st, { title: N(st.title), text: typeof st.text === 'object' ? TX(st.text) : N(st.text) })) })) }); }
_kitRunner() { if (!this._kr) { this._tourMaps(); this._kr = kitTourRunner({ tours: this._kitTours(), root: this._root, top: 48,
    layer: () => (this.state || {}).layer || 'guided',
    ok: (e) => !!(this._tourOk && this._tourOk[e] && this._tourOk[e](this.state || {})),
    doIt: (a) => { if (this._tourDo && this._tourDo[a]) this._tourDo[a](); },
    onEnd: () => { this._krOn = false; } }); } this._krOn = true; return this._kr; }
_setRootFn() {
if (!this._setRoot) this._setRoot = (el) => {
  if (this._root && this._onResize && typeof window !== 'undefined' && window.removeEventListener) window.removeEventListener('resize', this._onResize);
  this._root = el; if (el) el.__cmp = this; this._kitLook = !!(el && el.getAttribute && el.getAttribute('data-kit'));   // for the screenshots: the opening pinned at an instant (_pinOpening)
  if (el && typeof window !== 'undefined' && window.addEventListener) { this._onResize = () => { if ((this.state || {}).vw !== window.innerWidth) this.setState({ vw: window.innerWidth }); this._tourMeasure(); }; window.addEventListener('resize', this._onResize); }
  if (!el) this._tourStop();
};
return this._setRoot;
}
_tourStop() { (this._tourT || []).forEach((h) => clearTimeout(h)); this._tourT = []; if (this._tlRaf && typeof window !== 'undefined' && window.cancelAnimationFrame) window.cancelAnimationFrame(this._tlRaf); this._tlRaf = null; }
// the coach card's place: a corner of the window that does not cover the target
_cardSpot(r) {
const W = (typeof window !== 'undefined' && window.innerWidth) || 1440, H = (typeof window !== 'undefined' && window.innerHeight) || 900;
const cw = Math.min(380, W - 40) + 20, ch = 330, box = { br: [W - cw, H - ch, W, H], bl: [0, H - ch, cw, H], tr: [W - cw, 0, W, ch], tl: [0, 0, cw, ch] };
const over = (b) => Math.max(0, Math.min(b[2], r.right) - Math.max(b[0], r.left)) * Math.max(0, Math.min(b[3], r.bottom) - Math.max(b[1], r.top));
let best = 'br', bo = Infinity; ['br', 'bl', 'tr', 'tl'].forEach((k) => { const o = over(box[k]); if (o < bo - 1e-6) { bo = o; best = k; } }); return best;
}
// the ring: measured from the element with data-tour="<target>", relative to the viewer's root
_tourMeasure() {
const s = this.state || {}, root = this._root, st = tourStep(TOURS, s.tour);
let ring = null, card = s.card || 'br';
let miss = null;
if (st && root && root.querySelector) { const el = root.querySelector('[data-tour="' + st.target + '"]'), W = (typeof window !== 'undefined' && window.innerWidth) || 1440;
  miss = st.target;
  if (el && el.getBoundingClientRect) { const r = el.getBoundingClientRect(), R = root.getBoundingClientRect();
    if ((r.width > 0 || r.height > 0) && r.right > 0 && r.left < W) { miss = null; ring = { l: Math.round(r.left - R.left - 6), t: Math.round(r.top - R.top - 6), w: Math.round(r.width + 12), h: Math.round(r.height + 12) };
      card = this._cardSpot(r); } } }
if (root && root.scrollLeft) root.scrollLeft = 0;          // never scrolled sideways (the root clips, it does not scroll)
const key = JSON.stringify([ring, card, miss]);
if (key !== this._ringKey) { this._ringKey = key; this.setState({ ring: ring, card: card, ringMiss: miss }); }
}
// while a tour is shown its frame follows its target on every animation frame (layout, scroll, a menu opening, the page's
// own animations); the loop stops with the tour, the page hidden or the frame unmounted
_tourLoop() { if (this._tlRaf || typeof window === 'undefined' || !window.requestAnimationFrame) return;
  const f = () => { this._tlRaf = null; const s = this.state || {}; if (!s.tour || !this._root || (typeof document !== 'undefined' && document.hidden)) return;
    this._tourMeasure(); this._tlRaf = window.requestAnimationFrame(f); };
  this._tlRaf = window.requestAnimationFrame(f); }
// D-249 (V18): the canvas page-bg behind everything of the page, at the page's size -- mounted with the interface, on the
// page's own ground; NO quiet zone anywhere on the page (no halo: legibility comes from the whole background's blur and veil,
// the module's, and from the page's own opaque elements); it moves only with Motion on (the module stills itself under
// reduced motion and while the page is hidden); it pauses while a window covers the page whole (a dialog, the layouts editor)
_bgFn() { if (!this._bgF) this._bgF = (el) => { if (el === this._bgEl) return; if (this._bg) { this._bg.destroy(); this._bg = null; } if (this._bgEl) this._bgEl.__waves = null;
    this._bgEl = el || null; this._bgPaused = false;
    if (el) { const st = this._bgState(); this._bg = Waves.mount(el, { palette: st.palette, ground: 'page', version: st.version, motion: st.motion, clock: () => this._seqS(), hidden: !(this.state || {}).entered });
      if (!(this.state || {}).entered) { this._seqMount(); } else this._bg.setFocus(Waves.focusFor(!((Waves.palettes || {})[st.palette] || {}).dark, el.clientWidth || 1440), 0, -1e9);
      if (st.covered) { this._bg.pause(true); this._bgPaused = true; } el.__waves = this._bg; this._bgPrev = st;
      if (!this._bgOn && typeof window !== 'undefined' && window.addEventListener) { this._bgOn = true; this._bgResize = () => { if (this._bg) { this._bg.resize(); if (!(this.state || {}).entered) { this._tPage = null; this._seqMount(); } } }; window.addEventListener('resize', this._bgResize); } } };
  return this._bgF; }
_bgState() { const s = this.state || {}; return { palette: this._palNow || s.pal || this.props.palette || 'forest', version: 'A', motion: s.motion !== false, covered: !!(s.dlg || s.layoutOpen) }; }
_bgOff() { this._seqStop(); if (this._bg) { this._bg.destroy(); this._bg = null; } if (this._bgEl) this._bgEl.__waves = null; this._bgEl = null;
  if (this._bgOn && typeof window !== 'undefined' && window.removeEventListener) window.removeEventListener('resize', this._bgResize); this._bgOn = false; }
_bgSync() { if (!this._bg) return; const st = this._bgState(), o = this._bgPrev || {}; this._bgPrev = st;
  if (st.palette !== o.palette) { this._bg.setPalette(st.palette); const s = this.state || {}, dark = !!((Waves.palettes || {})[st.palette] || {}).dark;
    if (s.entered) this._bg.setFocus(Waves.focusFor(!dark, (this._bgEl && this._bgEl.clientWidth) || 1440), 0, -1e9); else { this._tPage = null; this._seqMount(); } }
  if (st.version !== o.version) this._bg.setVersion(st.version); if (st.motion !== o.motion) this._bg.setMotion(st.motion);
  if (st.covered !== o.covered) { this._bg.pause(st.covered); this._bgPaused = st.covered; } }
// the kit's stepper in the Run step: kitStepper builds its DOM into the ref; painted again only when the model changed
_setRunStepFn() { if (!this._rsF) this._rsF = (el) => { this._rsEl = el || null; this._rsKey = null; this._paintStepper(); }; return this._rsF; }
_paintStepper() { const el = this._rsEl, m = this._rsModel; if (!el || !m || typeof kitStepper !== 'function') return;
  const k = JSON.stringify(m); if (k === this._rsKey) return; this._rsKey = k;
  kitStepper(el, { steps: m.steps, total: m.total, motion: m.motion, label: 'The run\u2019s steps' }); }
// ruling of 2026-12-12 (1): a status mark standing alone beside a name (a results card) is the kit's kitStatusIcon, the
// state's name from names.json; the dots of steps and substeps keep their state by colour and fill alone (GD9)
_stMark(id, st, reason) { const K = { done: 'done', attn: 'flagged', blocked: 'blocked', todo: 'notrun' }[st] || 'notrun', key = id + '|' + K + '|' + (reason || '');
  this._stM = this._stM || {}; if (!this._stM[key]) this._stM[key] = (el) => { if (!el || typeof kitStatusIcon !== 'function') return; el.innerHTML = '';
    el.appendChild(kitStatusIcon(el, K, { reason: reason || '' })); }; return this._stM[key]; }
// V19 (D-250): the kit look's top bar. kitTopbar is mounted once into the ref; the page's own controls are kitButtons put
// before "Layouts", with the ids and tour targets of the own look, calling the same handlers; their labels follow the state
_setKitBarFn() { if (!this._kbF) this._kbF = (el) => { if (!el || el === this._kbEl || typeof kitTopbar !== 'function') return; this._kbEl = el; el.innerHTML = '';
  const V = () => this.renderVals(), S = () => this.state || {}, doc = el.ownerDocument;
  const set = () => ({ layer: S().layer || 'guided', explain: S().xp === true, motion: S().motion !== false, palette: S().pal || this._palNow || this.props.palette || 'forest' });
  const bar = kitTopbar(el, { name: 'sbitool', viewer: false, layouts: '', layer: set().layer, settings: { value: set(),
    onChange: (k, v) => { if (k === 'layer') this.setState({ layer: v }); else if (k === 'explain') this.setState({ xp: !!v }); else if (k === 'motion') this.setState({ motion: !!v });
      else if (k === 'palette') this.setState({ pal: v }); },
    } });   // D-280: no section of the page's own (the Front page items are removed)
  const lay = bar.querySelector('#layouts-open'), mk = (label, o) => { const b = kitButton(doc, label, o); bar.insertBefore(b, lay); return b; };
  this._kb = { bar, pj: mk(V().projName, { kind: 'quiet', id: 'project-open', tour: 'project-open', onClick: (e) => V().togglePj(e) }),
    src: (() => { const sp = doc.createElement('span'); sp.className = 'kt-subj'; sp.setAttribute('data-tour', 'header-source'); sp.appendChild(doc.createElement('span')); bar.insertBefore(sp, lay); return sp; })(),
    wf: mk(V().wfName, { kind: 'quiet', id: 'workflows-open', tour: 'workflows-open', onClick: (e) => V().toggleWf(e) }),
    pf: mk('Project file', { kind: 'quiet', tour: 'pf-btn', onClick: (e) => V().togglePf(e) }),
    tu: mk('Tutorials', { kind: 'quiet', tour: 'tutorials', onClick: (e) => V().toggleTours(e) }) };
  this._kb.pj.setAttribute('aria-haspopup', 'true'); this._kb.wf.setAttribute('aria-haspopup', 'true');
  V().setPjBtn(this._kb.pj); V().setWfBtn(this._kb.wf); this._kbSync(); }; return this._kbF; }
_kbSync() { const k = this._kb; if (!k) return; const v = this.renderVals(), s = this.state || {}, txt = (b, t) => { const sp = b.querySelector('span'); if (sp && sp.textContent !== t) sp.textContent = t; };
  txt(k.pj, v.projName); txt(k.src, v.srcLabel || ''); txt(k.wf, v.wfName); k.src.style.display = v.srcLabel ? '' : 'none';
  k.wf.style.display = k.pf.style.display = v.projOn ? '' : 'none'; k.pj.setAttribute('aria-expanded', v.pjExpanded); k.wf.setAttribute('aria-expanded', v.wfExpanded);
  k.pf.setAttribute('aria-pressed', v.pfPressed); k.tu.setAttribute('aria-pressed', v.tlPressed); k.bar.kitSetLayer(s.layer || 'guided'); }
// the stored palette: read once; an id that is not one of the four, or a storage that is absent or throws, gives none
_palStored() { if (this._palRead === undefined) { let v = null; try { const ls = typeof localStorage !== 'undefined' ? localStorage : null; v = ls ? ls.getItem(PAL_KEY) : null; } catch (e) { v = null; }
    this._palRead = PAL_IDS.indexOf(v) >= 0 ? v : null; this._palSaved = this._palRead; } return this._palRead; }
componentDidMount() { this._tourMeasure(); }
componentDidUpdate() {
const s = this.state || {};
this._bgSync();
this._paintStepper();
this._kbSync();
if (this._kr && this._krOn && this._kr.state()) this._kr.update();
this._setKeys();
const k = s.tour ? [s.tour.id, s.tour.i, s.stage, s.dlg || '', !!s.pjOpen, s.proj === null, JSON.stringify(s.srcs || null).length, JSON.stringify(s.sum || null), JSON.stringify(s.sets || null).length, s.layer, s.wf, !!s.setOpen, !!s.cfg, s.info, !!s.layoutOpen, s.layStage, (s.path || []).length, !!s.ran, s.ex || '', !!s.pf, s.route || '', !!s.rsRun, JSON.stringify(s.rsDone || {}), JSON.stringify(s.cl || {}), !!s.pfile, s.xp !== false, s.motion !== false, s.hov || '', s.archEx || ''].join('|') : '';
if (k === this._stepKey) return;
this._stepKey = k;
if (!k) { this._tourStop(); if (s.ring) { this._ringKey = null; this.setState({ ring: null }); } return; }
const st = tourStep(TOURS, s.tour), root = this._root;
if (st && root && root.querySelector) { const el = root.querySelector('[data-tour="' + st.target + '"]');
  const calm = typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  // the user's report of 2026-12-02 (the tutorial on the published page): scrollIntoView with inline 'nearest' scrolled the
  // page's root (overflow hidden is still scrollable by script) sideways when a target stood in a panel sliding out; the tour
  // now scrolls the WINDOW vertically only, and only when its target is on screen horizontally
  if (el && el.getBoundingClientRect && typeof window !== 'undefined' && window.scrollBy) { const r = el.getBoundingClientRect(), H = window.innerHeight || 900, W = window.innerWidth || 1440;
    if (r.width > 0 && r.right > 0 && r.left < W) { const dy = r.top < 70 ? r.top - 70 : r.bottom > H - 10 ? Math.min(r.top - 70, r.bottom - H + 10) : 0;
      if (dy) window.scrollBy({ top: dy, left: 0, behavior: calm ? 'auto' : 'smooth' }); } } }
this._tourMeasure();
this._tourStop();
this._tourT = [450, 950].map((ms) => setTimeout(() => this._tourMeasure(), ms));
this._tourLoop();
}
'''


def link_button(text, href, primary=False, tour=None):
    """A link to another frame, styled as the viewer's own button (text_button)."""
    if KIT_LOOK:   # V19: the kit's button (kitButton with href: a.kt-btn, kt-pri for the primary)
        return '<a href="%s"%s class="kt-btn%s">%s</a>' % (href, (' data-tour="%s"' % tour) if tour else "", " kt-pri" if primary else "", text)
    return ('<a href="%s"%s class="ib" style="display: inline-flex; align-items: center; box-sizing: border-box; min-height: 44px; padding: 10px 20px; '
            'font-size: 14px; font-weight: 500; font-family: %s; border-radius: 22px; text-decoration: none; color: var(--%s); background: %s; '
            'border: 1px solid var(--%s)">%s</a>' % (href, (' data-tour="%s"' % tour) if tour else "", G.SANS, "on-accent" if primary else "ink",
                                                    "var(--accent)" if primary else "transparent", "accent" if primary else "muted", text))


def ibtn(hole, aria, exid=None):
    """The "i" button of a setting (D-202): opens its explanation in the inspector; 38 px target."""
    if KIT_LOOK:   # V19: kitInfoButton's markup (kt-ib, the kit's info icon)
        return ('<button type="button" onClick="{{ %s }}" aria-label="%s" title="Explanation"%s class="kt-ib">%s</button>'
                % (hole, aria, (' data-ex="%s"' % exid) if exid else "", KIT_INFO_ICON))
    return ('<button type="button" onClick="{{ %s }}" aria-label="%s" title="Explanation"%s class="ib" style="flex: none; width: 38px; height: 38px; '
            'padding: 0; border: 1px solid var(--line); border-radius: 50%%; background: transparent; color: var(--accent); cursor: pointer; '
            'font-family: Georgia, serif; font-style: italic; font-size: 16px; font-weight: 600">i</button>'
            % (hole, aria, (' data-ex="%s"' % exid) if exid else ""))


def switch(label, checked, knob, track, state, handler, tour):
    """A labelled switch in the viewer's style (the architecture layout's Explanations switch)."""
    return ('<button type="button" role="switch" data-tour="%s" aria-checked="{{ %s }}" onClick="{{ %s }}" class="ib" '
            'style="flex: none; min-height: 44px; padding: 0 12px; display: flex; align-items: center; gap: 10px; border: none; border-radius: 22px; '
            'background: transparent; color: var(--ink); cursor: pointer; font-family: %s; font-size: 13px">%s'
            '<span aria-hidden="true" style="position: relative; width: 38px; height: 22px; box-sizing: border-box; border-radius: 11px; border: 1.5px solid var(--accent); '
            'background: {{ %s }}; transition: background-color .3s ease"><span class="dot" style="position: absolute; top: 2px; left: {{ %s }}; '
            'width: 15px; height: 15px; border-radius: 50%%; background: {{ %sDot }}; transition: left .3s ease"></span></span>'
            '<span style="min-width: 22px; font-size: 12px; color: var(--muted)">{{ %s }}</span></button>'
            % (tour, checked, handler, G.SANS, label, track, knob, handler, state))


def pfield(lab, value, fid, exid, mono=True, basis=110):
    """A field of a parameter with its "i" (the explanation of `exid`)."""
    return ('<div data-param="%s" style="display: flex; align-items: flex-end; gap: 6px; flex: 1 1 %dpx; min-width: 0">' % (exid, basis)
            + G.field(lab, value, fid, mono, basis) + ibtn("ex." + exid, "Explain: " + lab, exid) + '</div>')


def exchips(items):
    """Values stated in a text, each with its "i": a line of small labelled buttons."""
    return ('<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 14px">'
            + "".join('<span data-param="%s" style="display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--muted)">%s%s</span>'
                      % (i, lab, ibtn("ex." + i, "Explain: " + lab, i)) for lab, i in items) + '</div>')


def stepper_row(it):
    """One cluster setting: name, its i, its value and - / + (no input)."""
    sb = ('width: 38px; height: 38px; padding: 0; border: 1px solid var(--line); border-radius: 50%; background: transparent; color: var(--ink); '
          'cursor: pointer; font-family: ' + G.SANS + '; font-size: 17px; line-height: 1')
    return ('<div data-tour="{{ %s.tour }}" data-param="{{ %s.pid }}" style="display: flex; align-items: center; gap: 8px; min-height: 44px; border-top: 1px solid var(--line)">'
            '<span style="flex: 1 1 auto; font-size: 14px">{{ %s.label }}</span>'
            '<sc-if value="{{ %s.exOn }}" hint-placeholder-val="{{ true }}">' % (it, it, it, it) + ibtn(it + ".ex", "{{ %s.exAria }}" % it) + '</sc-if>'
            '<button type="button" onClick="{{ %s.minus }}" aria-label="Less: {{ %s.label }}" style="%s">&minus;</button>'
            '<span style="min-width: 96px; text-align: center; font-family: %s; font-size: 13px">{{ %s.value }}</span>'
            '<button type="button" onClick="{{ %s.plus }}" aria-label="More: {{ %s.label }}" style="%s">+</button></div>'
            % (it, it, sb, G.MONO, it, it, it, sb))


def hfield(lab, hole, fid, mono=False, basis=110):
    """G.field with its value from a hole (the data source's)."""
    return G.field(lab, "{{ %s }}" % hole, fid, mono, basis)


def strip_unit(med, lo, hi, seed, n, w=520, h=40):
    """G.strip_svg for a parameter of the synthetic data: illustrative values on the unit box."""
    rng = random.Random(seed)

    def x(u):
        return 6 + u * (w - 12)
    out = ('<svg role="img" aria-label="Illustrative pooled median and 90%% interval, with each window&#39;s median" viewBox="0 0 %d %d" '
           'style="width: 100%%; height: auto; display: block">' % (w, h))
    out += '<line x1="%.1f" y1="28" x2="%.1f" y2="28" class="s-line" stroke-width="1"/>' % (x(0), x(1))
    out += '<rect x="%.1f" y="24" width="%.1f" height="8" rx="4" class="f-mark" fill-opacity="0.3"/>' % (x(lo), x(hi) - x(lo))
    out += '<rect x="%.1f" y="18" width="2" height="20" class="f-mark"/>' % (x(med) - 1)
    for _ in range(n):
        u = min(0.98, max(0.02, rng.gauss(med, (hi - lo) / 3.3)))
        out += '<circle cx="%.1f" cy="%.1f" r="1.4" class="f-ink" fill-opacity="0.45"/>' % (x(u), 4 + rng.random() * 8)
    return out + "</svg>"


def synth_pool():
    """Illustrative pooled medians and 90% intervals on the unit box for the ten parameters (seeded; not computed)."""
    rng = random.Random(20261129)
    out = []
    for _ in SYNTH["params"]:
        med = rng.uniform(0.3, 0.7)
        half = rng.uniform(0.08, 0.2)
        out.append((med, max(0.02, med - half), min(0.98, med + half * rng.uniform(0.8, 1.2))))
    return out


def sphys(k, u):
    name, unit, a, b = SYNTH["params"][k]
    v = a + u * (b - a)
    return ("%.3f" % v) if b <= 0.1 else ("%.2f" % v) if b <= 1 else ("%.1f" % v)


def icon(d, label):
    return ('<svg aria-hidden="true" viewBox="0 0 20 20" style="width: 18px; height: 18px; display: block">'
            '<path d="%s" class="f-none s-ink" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
            '<span style="position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%%)">%s</span>' % (d, label))


def icon_button(d, label, handler, tour=None):
    if KIT_LOOK:   # V19: the kit's quiet icon button (kitButton with an icon)
        return ('<button type="button"%s onClick="{{ %s }}" aria-label="%s" title="%s" class="kt-btn kt-quiet" style="position: relative">%s</button>'
                % ((' data-tour="%s"' % tour) if tour else "", handler, label, label, icon(d, label)))
    return ('<button type="button"%s onClick="{{ %s }}" aria-label="%s" title="%s" class="ib" style="position: relative; width: 44px; height: 44px; '
            'padding: 0; display: flex; align-items: center; justify-content: center; background: transparent; border: none; '
            'border-radius: 50%%; cursor: pointer">%s</button>' % ((' data-tour="%s"' % tour) if tour else "", handler, label, label, icon(d, label)))


def segs_markup(lst, var):
    """A text with marks, rendered from its _segs segments (plain, sub, sup)."""
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">{{ %s.t }}</sc-if>'
            '<sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>' % (lst, var, var, var, var, var, var, var))


def text_button(hole, handler, primary=False, width="", tour=None, extra=""):
    if KIT_LOOK:   # V19: the kit's button (kitButton: kt-btn, kt-pri for the primary); a width given for layout is kept
        return ('<button type="button"%s%s onClick="{{ %s }}" class="kt-btn%s"%s>%s</button>'
                % ((' data-tour="%s"' % tour) if tour else "", extra, handler, " kt-pri" if primary else "", (' style="%s"' % width.strip()) if width.strip() else "", hole))
    return ('<button type="button"%s%s onClick="{{ %s }}" class="ib" style="min-height: 44px; %s padding: 10px 20px; font-size: 14px; font-weight: 500; '
            'font-family: %s; border-radius: 22px; cursor: pointer; color: var(--%s); background: %s; border: 1px solid var(--%s)">%s</button>'
            % ((' data-tour="%s"' % tour) if tour else "", extra, handler, width, G.SANS, "on-accent" if primary else "ink",
               "var(--accent)" if primary else "transparent", "accent" if primary else "muted", hole))


def frames():
    out = ""
    for j, (cx, cy) in enumerate(CENTRES):
        out += ('<div aria-hidden="true" style="position: absolute; left: calc(%.2f%% - 4px); top: calc(%.2f%% - 4px); width: calc(37.5%% + 2px); '
                'height: calc(37.5%% + 2px); border: 1px solid var(--line); border-radius: 14px; pointer-events: none">'
                '<span style="position: absolute; left: -3px; top: -18px; font-size: 11px; font-weight: 600; color: var(--muted)">%d</span></div>'
                % ((cx - 1) * 12.5, (cy - 1) * 12.5, j + 1))
    return out


# D-250 (V19, U14): the kit look. With KIT_LOOK the same sources give Main-Kit.dc.html: the top bar is the kit's (kitTopbar,
# with kitSettingsMenu; no section of the page's own since D-280), the page's own controls in it are kitButtons wired to the same
# handlers and carrying the same ids and tour targets, the root carries the kit's tokens and data-kit; the flow, circles,
# substep dots and the windows' content are the same markup in both frames
KIT_LOOK = False
KIT_INFO_ICON = ''
KIT_CLOSE_ICON = ''


# V19 (D-250): the page's bespoke buttons that do not go through a helper, put in the kit's classes in the kit look (each
# pattern must be found exactly as many times as given, so that a change of the own look cannot silently skip one)
KIT_SWAPS = [
    # the menus and the states' panel: the kit's menu box (kt-set) and floating box (kt-pop); only their place and size kept
    (re.compile(r'(<div id="(?:workflows-menu|project-menu|settings-menu|states-info-panel)"[^>]*?) style="([^"]*)"'),
     lambda m: m.group(1) + ' class="%s" style="%s"' % ('kt-pop' if 'states-info' in m.group(1) else 'kt-set',
                                                       '; '.join(d.strip() for d in m.group(2).split(';') if d.split(':', 1)[0].strip() in ('position', 'top', 'left', 'right', 'width', 'max-width', 'max-height', 'overflow-y'))), 4),
    # the transparent click-catchers behind them: the kit's kt-back
    (re.compile(r'(data-role="[a-z-]*-outside") style="position: absolute; inset: 0; z-index: 18; background: transparent"'), lambda m: m.group(1) + ' class="kt-back"', 4),
    # the "i" of the steps' marks: kitInfoButton's markup (kt-ib, the kit's info icon), on an opaque ground over the waves
    (re.compile(r'(<button type="button" id="states-info"[^>]*?) class="ib" style="[^"]*">i<'),
     lambda m: m.group(1) + ' class="kt-ib" style="background: var(--surface)">' + KIT_INFO_ICON + '<', 2),
    # a menu's row: the kit's menu item (kt-seti)
    (re.compile(r'class="ib" style="min-height: 44px; width: 100%; padding: 0 4px; background: transparent; border: none; cursor: pointer; text-align: left; font-family: [^;]*; '
                r'font-size: 14px; color: var\(--ink\); display: flex; align-items: center; gap: 12px[^"]*"'), lambda m: 'class="kt-seti"', 18),   # D-280: the Front page section's three rows are gone
    # the cluster route's problems: kitProblems' markup (Problems n, each "cannot be written" with its line)
    (re.compile(r'<div data-tour="cl-problem" role="alert" style="[^"]*"><sc-for list="\{\{ clProbs \}\}" as="cp" hint-placeholder-count="1"><p style="[^"]*">\{\{ cp\.t \}\}</p></sc-for></div>'),
     lambda m: ('<div data-tour="cl-problem" role="alert" class="kt-problems"><p class="kt-dl">{{ clProbHead }}</p><sc-for list="{{ clProbs }}" as="cp" hint-placeholder-count="1">'
                '<div class="kt-prb"><p class="kt-prh"><span class="kt-sev kt-refuse">cannot be written</span><span>{{ cp.t }}</span></p></div></sc-for></div>'), 1),
    # a results card: the kit's card (kitCard's kt-card), its padding that of the card's body, its dimming kept
    (re.compile(r'<div data-tour="\{\{ rc\.tour \}\}" style="flex: 1 1 260px; min-width: 0; box-sizing: border-box; padding: 20px; border: 1\.5px solid var\(--line\); border-radius: 20px; '
                r'display: flex; flex-direction: column; gap: 10px; opacity: \{\{ rc\.o \}\}"'),
     lambda m: '<div data-tour="{{ rc.tour }}" class="kt-card" style="flex: 1 1 260px; min-width: 0; padding: 11px; gap: 10px; opacity: {{ rc.o }}"', 1),
    # a source row's up / down / remove: the kit's icon button (kt-ib), the dimming kept
    (re.compile(r'class="ib" style="flex: none; width: 32px; height: 32px; padding: 0; border: none; border-radius: 50%; background: transparent; color: var\(--ink\); cursor: pointer; '
                r'(opacity: \{\{ r\.\w+ \}\}; )?display: flex; align-items: center; justify-content: center"'),
     lambda m: 'class="kt-ib"' + (' style="%s"' % m.group(1).strip() if m.group(1) else ''), 12),
    # a Run stage's button: the kit's primary button, quiet once the stage is done
    (re.compile(r'<button type="button" aria-disabled="\{\{ rs\.dis \}\}" onClick="\{\{ rs\.start \}\}" class="ib" style="[^"]*">'),
     lambda m: '<button type="button" aria-disabled="{{ rs.dis }}" onClick="{{ rs.start }}" class="kt-btn {{ rs.kCls }}">', 1),
]


# V19 (D-250, item 1): the remaining controls of the steps' windows, the sources, the Summary and the dialogs, by the handler
# they call: the kit's class replaces the own look's class and visual style; only layout properties are kept (flex, widths,
# order, opacity, display); a role=radio / checkbox carries its state in aria-pressed too, which the kit's classes read.
# The architecture's drawn blocks (goEnc ... fr.pick), the step circles and dots stay (GD9, V16); menus, the "i" buttons
# and the tutorials are items 2 and 3.
KIT_BY_HANDLER = {
    'dd.pick': ('kt-btn kt-quiet kt-sm', 1), 'dk.pick': ('kt-chip', 1), 'pk.pick': ('kt-chip', 1), 'srcNR.openAdd': ('kt-btn', 1), 'srcNS.openAdd': ('kt-btn', 1), 'srcRecs.openAdd': ('kt-btn', 1), 'srcSims.openAdd': ('kt-btn', 1),
    'cr.pick': ('kt-chip', 1), 'hr.pick': ('kt-chip', 1), 'rr.pick': ('kt-btn kt-quiet', 1), 'rc.pick': ('kt-chip', 1),
    'cf.toggle': ('kt-btn', 1), 'sr.toggle': ('kt-chip', 1), 'addSet': ('kt-btn', 1), 'st2.pick': ('kt-chip', 1),
    'setEd.toggleCfg': ('kt-chip', 1), 'setEd.togglePf': ('kt-chip', 1), 'setEd.pickIn': ('kt-chk', 1), 'setEd.pickOut': ('kt-chk', 1),
    'lt.pick': ('kt-chip', 1), 'skip': ('kt-btn', 1),
    'ro.pick': ('kt-card', 1), 'fm.pick': ('kt-card', 1), 'le.pick': ('kt-card', 1),
}
KIT_BY_ROLE = {'np-new': 'kt-card', 'np-open': 'kt-card'}   # the no-project page's two large actions (their handlers also serve the project menu)
# a row that is a button and holds two texts side by side wraps as a row does (kt-btn alone is one nowrap line)
KIT_EXTRA = {'rr.pick': ['white-space: normal', 'padding: 3px 4px', 'justify-content: flex-start']}
KIT_KEEP = ('flex', 'flex-grow', 'flex-shrink', 'flex-basis', 'min-width', 'max-width', 'width', 'order', 'opacity', 'display', 'text-align',
            'align-items', 'justify-content', 'gap', 'flex-direction', 'flex-wrap', 'position')


def _kit_btn(m):
    tag = m.group(0)
    h, r = re.search(r'onClick="\{\{ ([^}]*?) \}\}"', tag), re.search(r' data-role="([^"]*)"', tag)
    if r and r.group(1) in KIT_BY_ROLE:
        cls = KIT_BY_ROLE[r.group(1)]
    elif h and h.group(1) in KIT_BY_HANDLER:
        cls = KIT_BY_HANDLER[h.group(1)][0]
    else:
        return tag
    st = re.search(r' style="([^"]*)"', tag)
    keep = []
    if st:
        for decl in st.group(1).split(';'):
            k = decl.split(':', 1)[0].strip()
            if k in KIT_KEEP and decl.strip():
                keep.append(decl.strip())
        keep += KIT_EXTRA.get(h.group(1) if h else '', [])
        if 'kt-card' in cls:
            keep += ['padding: 11px', 'font: inherit', 'color: inherit', 'cursor: pointer']   # the card's body padding (kt-cb); a button card takes the page's type, as kt-btn does
    tag = re.sub(r' class="[^"]*"', '', tag)
    tag = re.sub(r' style="[^"]*"', '', tag)
    chk = re.search(r' aria-checked="(\{\{ [^}]* \}\})"', tag)
    if chk and 'aria-pressed' not in tag:
        tag = tag[:-1] + ' aria-pressed="%s"' % chk.group(1) + '>'
    return tag[:-1] + ' class="%s"' % cls + ((' style="%s"' % '; '.join(keep)) if keep else '') + '>'


def _kit_text(m):
    # V19 (D-250): every text field of the page in the kit's text field (kitTextField's kt-text, kt-mono for a path or a key);
    # only its layout properties are kept
    tag = m.group(0)
    st = re.search(r' style="([^"]*)"', tag)
    mono = bool(st and 'JetBrains' in st.group(1))
    keep = [d.strip() for d in (st.group(1).split(';') if st else []) if d.split(':', 1)[0].strip() in ('flex', 'flex-grow', 'flex-basis', 'min-width', 'max-width', 'width') and d.strip()]
    tag = re.sub(r' style="[^"]*"', '', tag)
    end = '/>' if tag.endswith('/>') else '>'
    return tag[:-len(end)] + ' class="kt-text%s"' % (' kt-mono' if mono else '') + ((' style="%s"' % '; '.join(keep)) if keep else '') + end


def kit_controls(markup):
    if not KIT_LOOK:
        return markup
    seen = {}
    def one(m):
        h = re.search(r'onClick="\{\{ ([^}]*?) \}\}"', m.group(0))
        if h and h.group(1) in KIT_BY_HANDLER:
            seen[h.group(1)] = seen.get(h.group(1), 0) + 1
        return _kit_btn(m)
    markup = re.sub(r'<button type="button"[^>]*>', one, markup)
    missing = [k for k in KIT_BY_HANDLER if k not in seen]
    assert not missing, ('V19: handlers not found in the markup', missing)
    markup, k = re.subn(r'<input [^>]*type="text"[^>]*>', _kit_text, markup)
    assert k == 19, ('V19: the text fields', k)
    markup, k = re.subn(r'(<p id="[^"]*-err" role="alert") style="margin: 0; font-size: 12px; color: var\(--flag\)"', r'\1 class="kt-perr"', markup)
    assert k == 5, ('V19: the fields\' problems', k)
    for rx, fn, n in KIT_SWAPS:
        markup, k = rx.subn(fn, markup)
        assert k == n, (rx.pattern[:60], k, n)
    return markup


def interactive(pal):
    # a substep's mark (D-236, V6.3): the steps' own four renderings at dot size, inline (lists) or placed on the outline
    # a state's dot (D-242, GD9 on the front page): the state's colour alone, no glyph, no dash; a substep's dot holds its
    # icon (V16.1) in the ink that contrasts with the colour; a thin ring of the ground keeps it apart from a line under it
    def minimark(v, size="12px", ico="0px", pos="", extra=""):
        return ('<span aria-hidden="true"%s style="%sflex: none; box-sizing: border-box; width: %s; height: %s; border-radius: 50%%; background: {{ %s.bBg }}; '
                'box-shadow: 0 0 0 1.5px var(--ground); display: inline-flex; align-items: center; justify-content: center; color: {{ %s.bFg }}">'
                '<sc-if value="{{ %s.iconOn }}" hint-placeholder-val="{{ true }}"><svg viewBox="0 0 20 20" style="width: %s; height: %s; display: block">'
                '<path d="{{ %s.icon }}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></sc-if></span>'
                % (extra, pos, size, size, v, v, v, ico, ico, v))
    sublist_t = ('<sc-for list="{{ LIST }}" as="sb" hint-placeholder-count="4"><span data-sub="{{ sb.st }}" title="{{ sb.tip }}" style="display: flex; align-items: center; gap: 7px; '
                 'line-height: 22px; white-space: nowrap">' + minimark("sb", "20px", "13px")
                 + '<span>{{ sb.name }}</span>'
                 '<span style="position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%)">: {{ sb.word }}</span></span></sc-for>')
    def sublist(lst):
        return sublist_t.replace("{{ LIST }}", "{{ %s }}" % lst)
    # the list above a circle of the whole flow (D-240, V11.1): in two columns keyed to the dots in order (1 2 / 3 4); each
    # name beside a small copy of its dot, the same colour and the same icon (D-242, V16.1)
    biglist_t = ('<sc-for list="{{ LIST }}" as="sb" hint-placeholder-count="4"><span data-sub="{{ sb.st }}" style="display: flex; align-items: center; gap: 8px; '
                 'line-height: 26px; white-space: nowrap">' + minimark("sb", "{{ geo.listDot }}px", "{{ geo.listIco }}px")
                 + '<span>{{ sb.name }}</span>'
                 '<span style="position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%)">: {{ sb.word }}</span></span></sc-for>')
    spikes, member = make_spikes()
    d_out, d_in = raster_paths(spikes, member)
    tokens = dict((k, [G.PALETTES[k]["ground"], G.PALETTES[k]["accent"]]) for k in G.ORDER)
    js = (JS.replace("__SPIKES__", json.dumps(spikes, separators=(",", ":")))
          .replace("__MEMBER__", json.dumps(member, separators=(",", ":"))).replace("__T__", "%g" % T_REC)
          .replace("__LOGO_METHODS__", LOGO_METHODS.strip()).replace("__PAL__", pal).replace("__TOKENS__", json.dumps(tokens, separators=(",", ":")))
          .replace("__ICONS__", json.dumps(ICONS, separators=(",", ":"))).replace("__PREV__", json.dumps(PREVIEWS, separators=(",", ":")))
          .replace("__TOUR_METHODS__", TOUR_METHODS.strip()).replace("__NAMES__", json.dumps(NAMES, separators=(",", ":")))
          .replace("__SYNTH__", json.dumps(SYNTH, separators=(",", ":"))).replace("__LOGO__", json.dumps(LOGO, separators=(",", ":")))
          .replace("__EXIDS__", json.dumps(EXIDS["groups"], separators=(",", ":")))
          .replace("/*WAVES*/", waves_js()).replace("/*PROJECT*/", project_json()).replace("/*KITCOMMIT*/", json.dumps(kit_build_mod().kit_commit())).replace("__ANIM__", json.dumps(anim_data(), separators=(",", ":"))).replace("__SUBTAB__", json.dumps([[a, b, c] for a, b, c, _ in SUBICON_TABLE], separators=(",", ":"), ensure_ascii=True))
          .replace("/*SPACE*/", _slice(_read(os.path.join(BUILDER, "space.js")), "function builderSpace("))
          .replace("/*KITPARTS*/", kit_build_mod().parts_js()).replace("/*MAIN_TOUR_RT*/", _slice(_read(os.path.join(PROTO, "shared", "tour_rt.js")), "function tourList("))
          .replace("/*EXPLAIN_RT*/", _slice(_read(os.path.join(PROTO, "shared", "explain_rt.js")), "function explainFor("))
          .replace("/*EXPLAIN_DB*/", json.dumps(explain_db(), separators=(",", ":"), ensure_ascii=False))
          .replace("/*TOURS*/", json.dumps(json.loads(_read(TOURS_PATH)), separators=(",", ":"), ensure_ascii=False)))
    for tok in ("/*SPACE*/", "/*MAIN_TOUR_RT*/", "/*EXPLAIN_RT*/", "/*EXPLAIN_DB*/", "/*TOURS*/", "__SPIKES__", "__MEMBER__", "__T__", "__LOGO_METHODS__", "__PAL__",
                "__TOKENS__", "__ICONS__", "__PREV__", "__TOUR_METHODS__", "__NAMES__", "__SYNTH__", "__LOGO__", "__EXIDS__", "__ANIM__", "__SUBTAB__", "/*WAVES*/", "/*PROJECT*/", "/*KITPARTS*/", "/*KITCOMMIT*/"):
        assert tok not in js, "a placeholder is left: " + tok
    assert "{{" not in js and "</script" not in js, "the logic holds a hole or a script end"
    dflt = G.PALETTES[pal]
    extra_css = "\n".join([
        # the kit's classes for its parts (kit_build.parts_css()): first, so that the page's own rules below win
        kit_build_mod().parts_css(),
        ".viewer{--ground:%s;--surface:%s;--line:%s;--ink:%s;--muted:%s;--accent:%s;--on-accent:%s;--flag:%s;--mark:%s;"
        "transition:background-color .4s ease,color .4s ease}" % (dflt["ground"], dflt["surface"], dflt["line"], dflt["ink"],
                                                                  dflt["muted"], dflt["accent"], dflt["on_accent"], dflt["flag"], dflt["mark"]),
        G.css(),
        # D-242 (GD9): the four states' colours and the ink of an icon on them, per palette (state_colours)
        "\n".join(".viewer.pal-%s,.pal-%s{%s}" % (k, k, "".join("--st-%s:%s;--st-%s-ink:%s;" % (s_, STCOL[k][s_][0], s_, STCOL[k][s_][1]) for s_ in ("done", "attn", "blocked", "todo")))
                  for k in list(G.ORDER) + list(FILM_PAL)),
        # the films' palettes' tokens (G.css() writes those of G.ORDER only)
        "\n".join(".pal-%s{--ground:%s;--surface:%s;--line:%s;--ink:%s;--muted:%s;--accent:%s;--on-accent:%s;--flag:%s;--mark:%s}"
                  % (k, q["ground"], q["surface"], q["line"], q["ink"], q["muted"], q["accent"], q["on_accent"], q["flag"], q["mark"]) for k, q in ((k, G.PALETTES[k]) for k in FILM_PAL)),
        # D-249 (V18.10): text on the page stands on the blurred waves; its muted ink is moved 40 % toward the ink so
        # that the worst pixel behind it keeps 4.5 : 1 (measured with h.contrast); windows and menus are opaque anyway
        "\n".join(".viewer.pal-%s [data-role=page]{--muted:%s}" % (k, _mix_hex(G.PALETTES[k]["muted"], G.PALETTES[k]["ink"], 0.6)) for k in list(G.ORDER) + list(FILM_PAL)),
        ".ns{vector-effect:non-scaling-stroke}",
        ".zoom{transition:left .5s cubic-bezier(.2,.7,.2,1),width .5s cubic-bezier(.2,.7,.2,1)}",
        ".fade{transition:opacity .45s ease,transform .45s ease}",
        ".dot{transition:opacity .25s ease,transform .25s ease}",
        ".thumb{transition:transform .3s cubic-bezier(.2,.7,.2,1)}",
        ".menu{transition:transform .35s cubic-bezier(.2,.7,.2,1),opacity .35s ease}",
        # a side panel scrolls: its rows keep their height (they never shrink to fit)
        "aside.menu>*{flex-shrink:0}",
        ".node{transition:width .5s cubic-bezier(.2,.7,.2,1),height .5s cubic-bezier(.2,.7,.2,1),max-width .5s ease,max-height .5s ease,opacity .35s ease,background-color .3s ease,margin-top .5s ease}",
        ".flowbar{transition:padding .5s cubic-bezier(.2,.7,.2,1)}",
        ".scrim{transition:opacity .4s ease}",
        ".scene{transition:transform .75s cubic-bezier(.3,.7,.2,1),opacity .5s ease}",
        ".bar{transition:height .5s cubic-bezier(.2,.7,.2,1),width .4s ease,border-color .3s ease,flex-grow .5s ease}",
        "@media (prefers-reduced-motion: reduce){.scene,.bar{transition:none}}",
        ".laywin{transition:opacity .4s ease,transform .5s cubic-bezier(.2,.8,.2,1)}",
        ".lcard{transition:opacity .25s ease,border-color .25s ease,transform .25s ease}.lcard:hover{border-color:var(--accent)}",
        "@media (prefers-reduced-motion: reduce){.laywin,.lcard{transition:none}}",
        ".sheet{transition:transform .5s cubic-bezier(.2,.8,.2,1),opacity .35s ease}",
        ".crow{transition:opacity .45s ease,transform .45s cubic-bezier(.2,.7,.2,1)}",
        ".cinfo{transition:max-height .45s cubic-bezier(.2,.7,.2,1),opacity .35s ease}",
        "@media (prefers-reduced-motion: reduce){.scrim,.sheet,.crow,.cinfo{transition:none}}",
        ".tring{transition:left .35s cubic-bezier(.2,.7,.2,1),top .35s cubic-bezier(.2,.7,.2,1),width .35s ease,height .35s ease}",
        "@media (prefers-reduced-motion: reduce){.tring{transition:none}}",
        ".ib{transition:background-color .2s ease}.ib:hover{background-color:var(--line)}",
        # Motion off in the settings menu (D-232, V1): nothing moves -- no transition, no animation, no playback, the logo still
        ".still,.still *{transition:none !important;animation:none !important}",
        # the drawing's top scene in the narrow two-column range (the audit of D-232's screenshots at 1100 px): tighter gaps
        "@media (max-width: 1240px){.stop{gap:4px !important;padding-left:10px !important;padding-right:10px !important}.stop .arr{width:12px !important}}",
    ])
    nav = ('<sc-for list="{{ layers }}" as="ly" hint-placeholder-count="4">'
           '<button type="button" onClick="{{ ly.pick }}" aria-current="{{ ly.current }}" style="min-height: 44px; padding: 0 2px; font-size: 14px; '
           'font-family: %s; font-weight: {{ ly.weight }}; color: {{ ly.color }}; background: transparent; border: none; border-bottom: {{ ly.border }}; '
           'cursor: pointer; transition: color .3s ease, border-color .3s ease">{{ ly.label }}</button></sc-for>' % G.SANS)
    swatches = ('<sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4">'
                '<button type="button" onClick="{{ p.pick }}" aria-label="Palette {{ p.label }}" title="{{ p.label }}" style="width: 44px; height: 44px; padding: 0; '
                'border: none; background: transparent; cursor: pointer; display: flex; align-items: center; justify-content: center">'
                '<span class="dot" style="width: 18px; height: 18px; border-radius: 50%; background: {{ p.bg }}; box-shadow: {{ p.ring }}"></span>'
                '</button></sc-for>')
    # the top bar (D-232, V1): the layer switch, the explanations, the motion and the palette leave it; its right end holds ONE
    # control, the gear "Settings", with the current layer's name beside it (text only)
    gear = ('<button type="button" id="settings-open" data-tour="settings-open" ref="{{ setGear }}" onClick="{{ toggleSettings }}" aria-haspopup="true" '
            'aria-expanded="{{ setExpanded }}" aria-controls="settings-menu" class="ib" style="flex: none; min-height: 44px; padding: 0 16px 0 12px; display: flex; '
            'align-items: center; gap: 8px; border: 1px solid var(--line); border-radius: 22px; background: transparent; color: var(--ink); cursor: pointer; '
            'font-family: %s; font-size: 14px">%s<span>Settings</span></button>'
            % (G.SANS, '<svg aria-hidden="true" viewBox="0 0 20 20" style="width: 18px; height: 18px; display: block"><path d="%s" class="f-none s-ink" '
               'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>' % ICONS["gear"]))
    # the workflows' control (D-236, V6.1): its own icon (a branching flow) and the current workflow's name
    wfbtn = ('<button type="button" id="workflows-open" data-tour="workflows-open" ref="{{ setWfBtn }}" onClick="{{ toggleWf }}" aria-haspopup="true" '
             'aria-expanded="{{ wfExpanded }}" aria-controls="workflows-menu" title="Workflow: {{ wfName }}" class="ib" style="flex: 0 1 auto; min-width: 0; min-height: 44px; padding: 0 14px 0 10px; display: flex; '
             'align-items: center; gap: 8px; border: 1px solid var(--line); border-radius: 22px; background: transparent; color: var(--ink); cursor: pointer; '
             'font-family: %s; font-size: 14px">%s<span class="wfname" style="min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ wfName }}</span><svg aria-hidden="true" viewBox="0 0 12 12" style="flex: none; width: 10px; height: 10px; display: block">'
             '<path d="M2.5 4.5L6 8l3.5-3.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
             % (G.SANS, '<svg aria-hidden="true" viewBox="0 0 20 20" style="flex: none; width: 18px; height: 18px; display: block"><path d="%s" class="f-none s-ink" '
                'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>' % ICONS["branch"]))
    # the project control (D-242, V16.5a): where the workflow control stood -- its icon and the current project's name
    pjbtn = ('<button type="button" id="project-open" data-tour="project-open" ref="{{ setPjBtn }}" onClick="{{ togglePj }}" aria-haspopup="true" '
             'aria-expanded="{{ pjExpanded }}" aria-controls="project-menu" title="Project: {{ projDir }}" class="ib" style="flex: none; min-height: 44px; max-width: 260px; padding: 0 14px 0 10px; display: flex; '
             'align-items: center; gap: 8px; border: 1px solid var(--line); border-radius: 22px; background: transparent; color: var(--ink); cursor: pointer; '
             'font-family: %s; font-size: 14px">%s<span style="min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 600">{{ projName }}</span>'
             '<svg aria-hidden="true" viewBox="0 0 12 12" style="flex: none; width: 10px; height: 10px; display: block">'
             '<path d="M2.5 4.5L6 8l3.5-3.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
             % (G.SANS, '<svg aria-hidden="true" viewBox="0 0 20 20" style="flex: none; width: 18px; height: 18px; display: block"><path d="%s" class="f-none s-ink" '
                'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>' % ICONS["project"]))
    # the top bar (D-232, V1; D-242, V16.5a): the project control at the left; at the right the workflow control immediately
    # beside "Project file", then Tutorials, the layer's name and the gear. With no project open, neither the workflow nor
    # the project file
    header = ('<header style="position: relative; z-index: {{ hdrZ }}; background: var(--ground); display: flex; flex-wrap: nowrap; align-items: center; gap: 8px 20px; padding: 8px 40px; border-bottom: 1px solid var(--line)">'
              '<div style="flex: none; font-size: 15px; font-weight: 600; letter-spacing: 0.01em">sbitool</div>'
              + pjbtn + '<span class="hsrc" style="flex: 0 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 13px; color: var(--muted)">'
              '<span data-tour="header-source" style="color: var(--ink)">{{ srcLabel }}</span></span><div style="flex-grow: 1"></div>'
              '<sc-if value="{{ projOn }}" hint-placeholder-val="{{ true }}"><div data-role="wf-pf" style="flex: 0 1 auto; min-width: 0; display: flex; align-items: center; gap: 8px">%s%s</div></sc-if>'
              '%s<span id="settings-layer-name" style="flex: none; font-size: 13px; color: var(--muted)">{{ layerName }}</span>%s</header>'
              % (wfbtn, text_button("Project file", "togglePf", tour="pf-btn", extra=' aria-pressed="{{ pfPressed }}"', width="flex: none;"),
                 text_button("Tutorials", "toggleTours", tour="tutorials", extra=' aria-pressed="{{ tlPressed }}"', width="flex: none;"), gear))
    if KIT_LOOK:
        header = '<div data-role="kitbar" ref="{{ setKitBar }}" style="position: relative; z-index: {{ hdrZ }}"></div>'
    def disc(d_hole, size=36, ground="ground"):
        return ('<span aria-hidden="true" style="flex: none; width: %dpx; height: %dpx; border-radius: 50%%; background: var(--%s); display: flex; '
                'align-items: center; justify-content: center"><svg viewBox="0 0 20 20" style="width: 18px; height: 18px; display: block">'
                '<path d="%s" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
                % (size, size, ground, d_hole))

    def mhead(key, text):
        return ('<div style="display: flex; align-items: center; gap: 10px; margin-top: 4px">' + disc(ICONS[key])
                + '<span style="font-size: 12px; color: var(--muted)">' + text + '</span></div>')
    rowbtn = ('min-height: 44px; width: 100%; padding: 0 4px; background: transparent; border: none; cursor: pointer; text-align: left; '
              'font-family: ' + G.SANS + '; font-size: 14px; color: var(--ink); display: flex; align-items: center; gap: 12px')
    # the settings menu (D-232, V1): a drop-down from the gear, in this order: Layer, Explanations, Motion, Palette; then what
    # the old general settings held that is not a step: the data shown, the layouts editor, the opening logo
    def sw(label, sid, checked, knob, track, state, handler):
        return ('<button type="button" role="switch" id="%s" data-tour="%s" aria-checked="{{ %s }}" onClick="{{ %s }}" class="ib" style="%s; border-radius: 22px">'
                '<span style="flex: 1 1 auto; padding-left: 10px">%s</span>'
                '<span aria-hidden="true" style="position: relative; flex: none; width: 38px; height: 22px; box-sizing: border-box; border-radius: 11px; border: 1.5px solid var(--accent); '
                'background: {{ %s }}; transition: background-color .3s ease"><span class="dot" style="position: absolute; top: 2px; left: {{ %s }}; '
                'width: 15px; height: 15px; border-radius: 50%%; background: {{ %sDot }}; transition: left .3s ease"></span></span>'
                '<span style="min-width: 22px; font-size: 12px; color: var(--muted)">{{ %s }}</span></button>'
                % (sid, sid, checked, handler, rowbtn, label, track, knob, handler, state))

    def mlabel(text):
        if KIT_LOOK:   # V19: the kit menu's section heading
            return '<p class="kt-seth">' + text + '</p>'
        return ('<p style="margin: 8px 0 0 10px; font-size: 11px; color: var(--muted)">' + text + '</p>')
    menu = ('<sc-if value="{{ siOpen }}" hint-placeholder-val="{{ false }}"><div onClick="{{ closeSi }}" aria-hidden="true" data-role="states-info-outside" '
            'style="position: absolute; inset: 0; z-index: 18; background: transparent"></div></sc-if>'
            '<sc-if value="{{ setOpen }}" hint-placeholder-val="{{ false }}"><div onClick="{{ closeSettings }}" aria-hidden="true" data-role="settings-outside" '
            'style="position: absolute; inset: 0; z-index: 18; background: transparent"></div>'
            '<div id="settings-menu" data-tour="settings-menu" ref="{{ setMenuEl }}" role="dialog" aria-label="Settings" style="position: absolute; top: 58px; right: 32px; '
            'z-index: 19; width: 300px; max-width: calc(100% - 48px); max-height: calc(100vh - 80px); overflow-y: auto; box-sizing: border-box; padding: 10px 10px 12px; '
            'display: flex; flex-direction: column; gap: 2px; background: var(--surface); border: 1px solid var(--line); border-radius: 18px; '
            'box-shadow: 0 12px 40px color-mix(in srgb, var(--ink) 14%, transparent)">'
            + mlabel("Layer")
            + '<div role="radiogroup" aria-label="Layer" data-tour="settings-layer" style="display: flex; flex-direction: column"><sc-for list="{{ setLayers }}" as="ly" hint-placeholder-count="4">'
            '<button type="button" role="radio" id="{{ ly.id }}" aria-checked="{{ ly.checked }}" onClick="{{ ly.pick }}" class="ib" style="' + rowbtn + '; border-radius: 22px">'
            # D-246 (U3): the chosen item marked by a check
            + '<svg aria-hidden="true" viewBox="0 0 12 12" style="flex: none; width: 14px; height: 14px; margin-left: 12px; display: block; opacity: {{ ly.chk }}"><path d="M2.5 6.4l2.3 2.3 4.7-5.2" fill="none" stroke="var(--accent)" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>' +
            '<span style="flex: 1 1 auto; font-weight: {{ ly.weight }}">{{ ly.label }}</span>'
            '<span style="font-size: 12px; color: var(--muted)">{{ ly.desc }}</span></button></sc-for></div>'
            + '<div style="height: 1px; margin: 6px 10px; background: var(--line)"></div>'
            + sw("Explanations", "settings-explain", "xpChecked", "xpKnob", "xpTrack", "xpLabel", "toggleXp")
            + sw("Motion", "settings-motion", "motionChecked", "motionKnob", "motionTrack", "motionLabel", "toggleMotion")
            + '<div style="height: 1px; margin: 6px 10px; background: var(--line)"></div>' + mlabel("Palette")
            # D-246 (U3): the palette as its ring and its name, the chosen one checked
            + '<div role="radiogroup" aria-label="Palette" data-tour="settings-palette" style="display: flex; flex-direction: column"><sc-for list="{{ setPalettes }}" as="p" hint-placeholder-count="4">'
            '<button type="button" role="radio" id="{{ p.id }}" aria-checked="{{ p.checked }}" onClick="{{ p.pick }}" aria-label="Palette {{ p.label }}" class="ib" style="' + rowbtn + '; border-radius: 22px">'
            + '<svg aria-hidden="true" viewBox="0 0 12 12" style="flex: none; width: 14px; height: 14px; margin-left: 12px; display: block; opacity: {{ p.chk }}"><path d="M2.5 6.4l2.3 2.3 4.7-5.2" fill="none" stroke="var(--accent)" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>' + '<span class="dot" style="flex: none; width: 18px; height: 18px; border-radius: 50%; background: {{ p.bg }}; box-shadow: {{ p.ring }}"></span>'
            '<span style="flex: 1 1 auto">{{ p.label }}</span></button></sc-for></div>'
            # D-280 (the user, 2026-12-13): the Front page section and its three items (the opening logo again, the opening's
            # paler variant, the layouts editor) are removed; the menu ends with the palette
            + '</div></sc-if>')

    # the workflows' menu (D-236, V6.1): the title, every workflow with its steps (one selected), then the layouts the
    # page leads to
    def dest(text, href):
        return ('<a href="%s" class="ib" style="%s; border-radius: 22px; padding-left: 14px; text-decoration: none">%s</a>' % (href, rowbtn, text))
    # D-238 (V9.3): the results' three layouts take the place of the four "not built yet"; they are named by their frames
    nbrow = "".join(dest(t, h) for t, h in [("Network diagnostics", "Diagnostics.dc.html"), ("Posteriors", "Posteriors.dc.html"), ("Embeddings", "Embeddings.dc.html")])
    wfmenu = ('<sc-if value="{{ wfOpen }}" hint-placeholder-val="{{ false }}"><div onClick="{{ closeWf }}" aria-hidden="true" data-role="workflows-outside" '
              'style="position: absolute; inset: 0; z-index: 18; background: transparent"></div>'
              '<div id="workflows-menu" ref="{{ setWfMenu }}" role="dialog" aria-label="Workflows" style="position: absolute; top: 58px; right: {{ wfMenuR }}; '
              'z-index: 19; width: 340px; max-width: calc(100% - 48px); max-height: calc(100vh - 80px); overflow-y: auto; box-sizing: border-box; padding: 14px 10px 12px; '
              'display: flex; flex-direction: column; gap: 2px; background: var(--surface); border: 1px solid var(--line); border-radius: 18px; '
              'box-shadow: 0 12px 40px color-mix(in srgb, var(--ink) 14%, transparent)">'
              '<p style="margin: 0 10px; font-size: 16px; font-weight: 600; letter-spacing: -0.01em">From the recording to the posterior</p>'
              '<p style="margin: 2px 10px 6px; font-size: 12px; line-height: 1.45; color: var(--muted)">{{ introSteps }}</p>'
              + mlabel("Workflows")
              + '<div role="radiogroup" aria-label="Workflows" data-tour="workflows" style="display: flex; flex-direction: column"><sc-for list="{{ workflows }}" as="wk" hint-placeholder-count="4">'
              '<button type="button" role="radio" data-tour="{{ wk.tour }}" aria-checked="{{ wk.current }}" onClick="{{ wk.pick }}" class="ib" style="' + rowbtn + '; border-radius: 22px">'
              '<span aria-hidden="true" class="dot" style="flex: none; width: 8px; height: 8px; margin-left: 14px; border-radius: 50%; background: {{ wk.mark }}; '
              'border: 1.5px solid var(--accent)"></span>'
              '<span style="flex: 1 1 auto; font-weight: {{ wk.weight }}">{{ wk.label }}</span>'
              '<span style="font-size: 12px; color: var(--muted); padding-right: 8px">{{ wk.count }}</span></button></sc-for></div>'
              '<div style="height: 1px; margin: 6px 10px; background: var(--line)"></div>' + mlabel("Layouts")
              + '<div data-tour="dests" style="display: flex; flex-direction: column">'
              + dest("Processing", "Processing.dc.html") + dest("Neuronal dynamics", "Dynamics.dc.html") + dest("Model builder", "Builder.dc.html") + dest("How preprocessing works", "Preprocess.dc.html")
              + nbrow + '</div></div></sc-if>')
    # ---- D-242 (V16.5): the projects' menu, the two dialogs, the page with no project
    def sicon(key, size=18, sw=1.5):
        return ('<svg aria-hidden="true" viewBox="0 0 20 20" style="flex: none; width: %dpx; height: %dpx; display: block"><path d="%s" fill="none" stroke="currentColor" '
                'stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/></svg>' % (size, size, ICONS[key], sw))
    divider = '<div style="height: 1px; margin: 6px 10px; background: var(--line)"></div>'
    pjmenu = ('<sc-if value="{{ pjOpen }}" hint-placeholder-val="{{ false }}"><div onClick="{{ closePj }}" aria-hidden="true" data-role="project-outside" '
              'style="position: absolute; inset: 0; z-index: 18; background: transparent"></div>'
              '<div id="project-menu" data-tour="project-menu" ref="{{ setPjMenu }}" role="dialog" aria-label="Projects" style="position: absolute; top: 58px; left: 96px; '
              'z-index: 19; width: 380px; max-width: calc(100% - 48px); max-height: calc(100vh - 80px); overflow-y: auto; box-sizing: border-box; padding: 10px 10px 12px; '
              'display: flex; flex-direction: column; gap: 2px; background: var(--surface); border: 1px solid var(--line); border-radius: 18px; '
              'box-shadow: 0 12px 40px color-mix(in srgb, var(--ink) 14%, transparent)">'
              + mlabel("Project")
              + '<sc-if value="{{ projOn }}" hint-placeholder-val="{{ true }}"><div data-role="pj-current" style="display: flex; align-items: flex-start; gap: 10px; padding: 6px 10px 8px 14px">'
              + sicon("project") + '<span style="min-width: 0"><span style="display: block; font-size: 14px; font-weight: 600">{{ projName }}</span>'
              '<span style="display: block; font-family: ' + G.MONO + '; font-size: 12px; color: var(--muted); overflow-wrap: anywhere">{{ projDir }}</span></span></div></sc-if>'
              '<sc-if value="{{ noProj }}" hint-placeholder-val="{{ false }}"><p style="margin: 2px 14px 6px; font-size: 13px; color: var(--muted)">None open</p></sc-if>'
              '<sc-if value="{{ recentOn }}" hint-placeholder-val="{{ true }}">' + mlabel("Recent")
              + '<div role="group" aria-label="Recent projects" style="display: flex; flex-direction: column"><sc-for list="{{ recentRows }}" as="rp" hint-placeholder-count="2">'
              '<button type="button" data-tour="{{ rp.tour }}" onClick="{{ rp.pick }}" class="ib" style="' + rowbtn + '; border-radius: 14px; padding: 4px 10px 4px 14px">'
              + sicon("folder") + '<span style="min-width: 0; display: flex; flex-direction: column"><span>{{ rp.name }}</span>'
              '<span style="font-family: ' + G.MONO + '; font-size: 11px; color: var(--muted); overflow-wrap: anywhere">{{ rp.dir }}</span></span></button></sc-for></div></sc-if>'
              # D-246 (U3): the data shown -- the example or the synthetic tutorial data -- is chosen where the project is
              + mlabel("Data") + '<div role="radiogroup" aria-label="Data" data-tour="menu-data" style="display: flex; flex-direction: column"><sc-for list="{{ sources }}" as="so" hint-placeholder-count="2">'
              '<button type="button" role="radio" aria-checked="{{ so.pressed }}" onClick="{{ so.pick }}" class="ib" style="' + rowbtn + '; border-radius: 22px">'
              + '<svg aria-hidden="true" viewBox="0 0 12 12" style="flex: none; width: 14px; height: 14px; margin-left: 12px; display: block; opacity: {{ so.chk }}"><path d="M2.5 6.4l2.3 2.3 4.7-5.2" fill="none" stroke="var(--accent)" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>' + '<span style="flex: 1 1 auto; font-weight: {{ so.weight }}">{{ so.label }}</span></button></sc-for></div>'
              + divider
              + '<button type="button" data-tour="pj-new" onClick="{{ openNew }}" class="ib" style="' + rowbtn + '; border-radius: 22px; padding-left: 14px">' + sicon("add") + 'New project</button>'
              '<button type="button" data-tour="pj-open" onClick="{{ openOpen }}" class="ib" style="' + rowbtn + '; border-radius: 22px; padding-left: 14px">' + sicon("folder") + 'Open a project</button>'
              '<sc-if value="{{ closeProjOn }}" hint-placeholder-val="{{ true }}"><button type="button" data-tour="pj-close" onClick="{{ closeProject }}" class="ib" style="' + rowbtn
              + '; border-radius: 22px; padding-left: 14px">' + sicon("close") + 'Close the project</button></sc-if></div></sc-if>')
    # a field of a dialog: its label, the input, its refusal (named, under it)
    def dfield(label, fid, val, handler, inv, err, errOn, mono=True, tag="", ph="", tour=False):
        return ('<div data-display="%s: a field of the dialog" style="display: flex; flex-direction: column; gap: 4px">'
                '<label for="%s" style="display: flex; align-items: baseline; gap: 8px; font-size: 13px; font-weight: 600">%s%s</label>'
                '<input id="%s" %s="%s" type="text" value="{{ %s }}" onChange="{{ %s }}" aria-invalid="{{ %s }}" aria-describedby="%s-err" placeholder="%s" autocomplete="off" spellcheck="false" '
                'style="box-sizing: border-box; width: 100%%; min-height: 40px; padding: 8px 12px; border: 1px solid var(--line); border-radius: 12px; background: var(--ground); '
                'color: var(--ink); font-family: %s; font-size: 13px"/>'
                '<sc-if value="{{ %s }}" hint-placeholder-val="{{ false }}"><p id="%s-err" role="alert" style="margin: 0; font-size: 12px; color: var(--flag)">{{ %s }}</p></sc-if></div>'
                % (label, fid, label, ('<span style="font-size: 11px; font-weight: 400; color: var(--muted)">' + tag + '</span>') if tag else "", fid, "data-tour" if tour else "data-role", fid, val, handler, inv, fid, ph,
                   G.MONO if mono else G.SANS, errOn, fid, err))
    def ftag(text):
        return '<span style="font-size: 11px; font-weight: 400; color: var(--muted)">' + text + '</span>'
    def dirlist(lst, tour):
        # the folder list of a dialog (illustrative: in the application the tool's server lists the folders)
        return ('<div data-tour="%s" style="display: flex; flex-direction: column; gap: 2px; padding: 6px 8px; border: 1px solid var(--line); border-radius: 12px">'
                '<p style="margin: 0 0 2px 4px; font-size: 11px; color: var(--muted)">Folders (example)</p>'
                '<sc-for list="{{ %s }}" as="dd" hint-placeholder-count="3"><div style="display: flex; flex-wrap: wrap; align-items: center; gap: 2px 4px">'
                '<button type="button" onClick="{{ dd.pick }}" class="ib" style="display: flex; align-items: center; gap: 6px; min-height: 32px; padding: 0 8px; border: none; border-radius: 10px; '
                'background: transparent; color: var(--ink); cursor: pointer; font-family: %s; font-size: 12px">%s{{ dd.dir }}/</button>'
                '<sc-for list="{{ dd.kids }}" as="dk" hint-placeholder-count="3"><button type="button" data-tour="{{ dk.tour }}" onClick="{{ dk.pick }}" class="ib" style="min-height: 28px; padding: 0 8px; '
                'border: 1px solid var(--line); border-radius: 14px; background: transparent; color: var(--muted); cursor: pointer; font-family: %s; font-size: 11px">{{ dk.name }}'
                '<sc-if value="{{ dk.what }}" hint-placeholder-val="{{ false }}"> &middot; {{ dk.what }}</sc-if></button></sc-for></div></sc-for></div>'
                % (tour, lst, G.MONO, sicon("folder", 15), G.MONO))
    def seg(lst, var, aria, tour=""):
        if KIT_LOOK:   # V19: the kit's segments inline (kitSeg with small: kt-dim of kt-seg, the choice in aria-pressed)
            return ('<div class="kt-dim" role="radiogroup" aria-label="%s"%s><sc-for list="{{ %s }}" as="%s" hint-placeholder-count="3">'
                    '<button type="button" class="kt-seg" role="radio" data-tour="{{ %s.tour }}" aria-checked="{{ %s.checked }}" aria-pressed="{{ %s.checked }}" onClick="{{ %s.pick }}">{{ %s.label }}</button></sc-for></div>'
                    % (aria, (' data-tour="%s"' % tour) if tour else "", lst, var, var, var, var, var, var))
        return ('<div role="radiogroup" aria-label="%s"%s style="display: inline-flex; flex-wrap: wrap; gap: 4px"><sc-for list="{{ %s }}" as="%s" hint-placeholder-count="3">'
                '<button type="button" role="radio" data-tour="{{ %s.tour }}" aria-checked="{{ %s.checked }}" onClick="{{ %s.pick }}" style="min-height: 32px; padding: 0 12px; '
                'border: 1px solid var(--line); border-radius: 16px; background: {{ %s.fill }}; color: {{ %s.fg }}; cursor: pointer; font-family: %s; font-size: 12px">{{ %s.label }}</button></sc-for></div>'
                % (aria, (' data-tour="%s"' % tour) if tour else "", lst, var, var, var, var, var, var, G.SANS, var))
    def chips(lst, var, aria):
        if KIT_LOOK:   # V19: the kit's chips (kitChip: kt-chip, the state in aria-pressed)
            return ('<div class="kt-row" role="group" aria-label="%s"><sc-for list="{{ %s }}" as="%s" hint-placeholder-count="3">'
                    '<button type="button" class="kt-chip" data-tour="{{ %s.tour }}" aria-pressed="{{ %s.pressed }}" onClick="{{ %s.pick }}">{{ %s.label }}</button></sc-for></div>'
                    % (aria, lst, var, var, var, var, var))
        return ('<div role="group" aria-label="%s" style="display: inline-flex; flex-wrap: wrap; gap: 4px"><sc-for list="{{ %s }}" as="%s" hint-placeholder-count="3">'
                '<button type="button" data-tour="{{ %s.tour }}" aria-pressed="{{ %s.pressed }}" onClick="{{ %s.pick }}" style="min-height: 32px; padding: 0 12px; '
                'border: 1px solid var(--line); border-radius: 16px; background: {{ %s.fill }}; color: {{ %s.fg }}; cursor: pointer; font-family: %s; font-size: 12px">{{ %s.label }}</button></sc-for></div>'
                % (aria, lst, var, var, var, var, var, var, G.SANS, var))
    def keytag(key, extra=""):
        # a configuration key, shown with its mark: every key of this page that the pipeline does not read is a proposal
        return ('<span data-key="%s" style="display: inline-flex; align-items: baseline; gap: 6px; font-size: 11px; color: var(--muted)"><code style="font-family: %s">%s%s</code>'
                '<span style="padding: 0 6px; border: 1px solid var(--line); border-radius: 8px">proposed</span></span>' % (key, G.MONO, key, extra))
    def infop(v):
        if KIT_LOOK:   # V19: kitInfoButton's markup: the kit's small "i" (kt-ib kt-exi, the info icon)
            return ('<sc-if value="{{ %s.on }}" hint-placeholder-val="{{ true }}"><button type="button" id="{{ %s.id }}" onClick="{{ %s.toggle }}" aria-expanded="{{ %s.exp }}" '
                    'aria-label="Explanation" title="Explanation" class="kt-ib kt-exi">%s</button></sc-if>' % (v, v, v, v, KIT_INFO_ICON))
        return ('<sc-if value="{{ %s.on }}" hint-placeholder-val="{{ true }}"><button type="button" id="{{ %s.id }}" onClick="{{ %s.toggle }}" aria-expanded="{{ %s.exp }}" aria-label="Explanation" '
                'title="Explanation" class="ib" style="flex: none; width: 30px; height: 30px; padding: 0; border: 1px solid var(--line); border-radius: 50%%; background: transparent; '
                'color: var(--accent); cursor: pointer; font-family: Georgia, serif; font-style: italic; font-size: 14px; font-weight: 600">i</button></sc-if>' % (v, v, v, v))
    def infotext(v):
        if KIT_LOOK:   # V19: the kit's explanation box
            return ('<sc-if value="{{ %s.open }}" hint-placeholder-val="{{ false }}"><sc-if value="{{ %s.on }}" hint-placeholder-val="{{ true }}"><div role="note" class="kt-exbox">'
                    '<p class="kt-dp">{{ %s.text }}</p></div></sc-if></sc-if>' % (v, v, v))
        return ('<sc-if value="{{ %s.open }}" hint-placeholder-val="{{ false }}"><sc-if value="{{ %s.on }}" hint-placeholder-val="{{ true }}"><p role="note" style="margin: 0; max-width: 720px; '
                'padding: 8px 12px; border: 1px solid var(--line); border-radius: 12px; background: var(--surface); font-size: 13px; line-height: 1.5">{{ %s.text }}</p></sc-if></sc-if>' % (v, v, v))
    # the list of sources (V16.3): one row per source -- its state's colour, its label (editable in place), its path, what
    # was found -- with up, down and remove; the list scrolls; "Add a source" opens a row to type or pick a folder
    def srclist(V, title, icon_key, exid=None, compact=False):
        row = ('<div role="listitem" data-tour="{{ r.tour }}" style="display: flex; flex-direction: column; gap: 2px; padding: 6px 0; border-top: 1px solid var(--line)">'
               '<div style="display: flex; align-items: center; gap: 8px; min-width: 0">'
               '<span aria-hidden="true" title="{{ r.stWord }}" style="flex: none; width: 10px; height: 10px; border-radius: 50%; background: {{ r.stFill }}; box-shadow: 0 0 0 1.5px var(--ground)"></span>'
               '<input type="text" value="{{ r.labelV }}" aria-label="{{ r.aria }}" onFocus="{{ r.focus }}" onChange="{{ r.input }}" onBlur="{{ r.commit }}" onKeyDown="{{ r.key }}" '
               'spellcheck="false" autocomplete="off" title="Label: click to rename" style="flex: 0 0 ' + ('110' if compact else '140') + 'px; min-width: 0; box-sizing: border-box; min-height: 34px; padding: 4px 8px; '
               'border: 1px solid transparent; border-radius: 10px; background: transparent; color: var(--ink); font-family: ' + G.SANS + '; font-size: 14px; font-weight: 600"/>'
               '<span title="{{ r.path }}" style="flex: 1 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-family: ' + G.MONO + '; font-size: 12px">{{ r.path }}</span>'
               + ('' if compact else '<span style="flex: 0 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; color: var(--muted)">{{ r.found }}</span>')
               + '<button type="button" onClick="{{ r.up }}" aria-disabled="{{ r.upDis }}" aria-label="Move {{ r.label }} up" title="Up" class="ib" style="flex: none; width: 32px; height: 32px; padding: 0; border: none; '
               'border-radius: 50%; background: transparent; color: var(--ink); cursor: pointer; opacity: {{ r.upO }}; display: flex; align-items: center; justify-content: center">' + sicon("up", 16) + '</button>'
               '<button type="button" onClick="{{ r.down }}" aria-disabled="{{ r.downDis }}" aria-label="Move {{ r.label }} down" title="Down" class="ib" style="flex: none; width: 32px; height: 32px; padding: 0; border: none; '
               'border-radius: 50%; background: transparent; color: var(--ink); cursor: pointer; opacity: {{ r.downO }}; display: flex; align-items: center; justify-content: center">' + sicon("down", 16) + '</button>'
               '<button type="button" onClick="{{ r.remove }}" aria-label="Remove {{ r.label }}" title="Remove" class="ib" style="flex: none; width: 32px; height: 32px; padding: 0; border: none; '
               'border-radius: 50%; background: transparent; color: var(--ink); cursor: pointer; display: flex; align-items: center; justify-content: center">' + sicon("remove", 16) + '</button></div>'
               '<sc-if value="{{ r.errOn }}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin: 0 0 0 18px; font-size: 12px; color: var(--flag)">{{ r.err }}</p></sc-if></div>')
        add = ('<sc-if value="{{ V.addOn }}" hint-placeholder-val="{{ false }}"><div data-tour="{{ V.tour }}-add" style="display: flex; flex-direction: column; gap: 6px; padding: 8px 10px; '
               'border: 1px solid var(--line); border-radius: 14px">'
               '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px 8px">'
               '<input type="text" value="{{ V.addPath }}" onChange="{{ V.addPathIn }}" onKeyDown="{{ V.addKey }}" aria-label="Folder or file of the new source" placeholder="/path/to/folder" '
               'spellcheck="false" autocomplete="off" style="flex: 1 1 220px; min-width: 0; box-sizing: border-box; min-height: 36px; padding: 6px 10px; border: 1px solid var(--line); border-radius: 10px; '
               'background: var(--ground); color: var(--ink); font-family: ' + G.MONO + '; font-size: 12px"/>'
               '<input type="text" value="{{ V.addLabel }}" onChange="{{ V.addLabelIn }}" onKeyDown="{{ V.addKey }}" aria-label="Label of the new source" placeholder="label" '
               'spellcheck="false" autocomplete="off" style="flex: 0 1 130px; min-width: 0; box-sizing: border-box; min-height: 36px; padding: 6px 10px; border: 1px solid var(--line); border-radius: 10px; '
               'background: var(--ground); color: var(--ink); font-family: ' + G.SANS + '; font-size: 13px; font-weight: 600"/>'
               + text_button("Add", "V.addGo", primary=True, tour="{{ V.tour }}-addgo") + text_button("Cancel", "V.cancelAdd") + '</div>'
               '<sc-if value="{{ V.addErrOn }}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin: 0; font-size: 12px; color: var(--flag)">{{ V.addErr }}</p></sc-if>'
               '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px"><span style="font-size: 11px; color: var(--muted); margin-right: 4px">'
               'Folders (example)</span><sc-for list="{{ V.picks }}" as="pk" hint-placeholder-count="3"><button type="button" onClick="{{ pk.pick }}" title="{{ pk.path }}" class="ib" '
               'style="display: inline-flex; align-items: center; gap: 4px; min-height: 28px; padding: 0 8px; border: 1px solid var(--line); border-radius: 14px; background: transparent; '
               'color: var(--muted); cursor: pointer; font-family: ' + G.MONO + '; font-size: 11px">' + sicon("folder", 13) + '{{ pk.name }}</button></sc-for></div></div></sc-if>')
        head = ('<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px">' + sicon(icon_key, 18) + '<span style="font-size: 15px; font-weight: 600">' + title + '</span>'
                '<span style="font-size: 12px; color: var(--muted)">{{ V.count }}</span>'
                + ('' if compact else keytag("{{ V.key }}", " = {label, path}"))
                + '<div style="flex-grow: 1"></div>'
                + (ibtn("V.exFn", "Explain: the sources", exid) if exid else "")
                + '<sc-if value="{{ V.addOff }}" hint-placeholder-val="{{ true }}"><button type="button" data-tour="{{ V.tour }}-open" onClick="{{ V.openAdd }}" class="ib" style="display: flex; align-items: center; gap: 6px; '
                'min-height: 36px; padding: 0 14px 0 10px; border: 1px solid var(--line); border-radius: 18px; background: transparent; color: var(--ink); cursor: pointer; font-family: ' + G.SANS + '; font-size: 13px">'
                + sicon("add", 15) + 'Add a source</button></sc-if></div>')
        body = ('<div role="list" aria-label="' + title + '" style="max-height: ' + ('150' if compact else '232') + 'px; overflow-y: auto; border-bottom: 1px solid var(--line)">'
                '<sc-for list="{{ V.rows }}" as="r" hint-placeholder-count="3">' + row + '</sc-for></div>')
        out = ('<div data-tour="{{ V.tour }}"' + ((' data-param="%s"' % exid) if exid else ' data-display="' + title + ': the sources of the new project"')
               + ' style="display: flex; flex-direction: column; gap: 6px; min-width: 0">' + head + body + add + '</div>')
        return out.replace("V.", V + ".")
    def dlg(cond, did, title, icon_key, inner, foot):
        if KIT_LOOK:   # V19: the dialog in the kit's floating box (kitPopover's kt-pop with its head kt-poph, title, close), behind kt-back
            return ('<sc-if value="{{ %s }}" hint-placeholder-val="{{ false }}"><div onClick="{{ dlgClose }}" aria-hidden="true" data-role="dialog-scrim" class="kt-back"></div>'
                    '<section id="%s" data-tour="%s" ref="{{ setDlg }}" role="dialog" aria-modal="true" aria-labelledby="%s-title" class="kt-pop" style="position: fixed; top: 50%%; left: 50%%; '
                    'transform: translate(-50%%, -50%%); width: 600px; max-width: calc(100vw - 48px); max-height: calc(100vh - 40px)">'
                    '<div class="kt-poph">%s<span id="%s-title" class="kt-popt" role="heading" aria-level="2">%s</span><span class="kt-grow"></span>%s</div>'
                    '<div style="display: flex; flex-direction: column; gap: 12px; padding-top: 10px">%s</div>'
                    '<div class="kt-row" style="padding-top: 10px; margin-top: 10px; border-top: 1px solid var(--hair)">%s</div></section></sc-if>'
                    % (cond, did, did, did, sicon(icon_key, 16), did, title,
                       '<button type="button" onClick="{{ dlgClose }}" aria-label="Close: %s" title="Close" class="kt-ib">%s</button>' % (title, KIT_CLOSE_ICON), inner, foot))
        return ('<sc-if value="{{ %s }}" hint-placeholder-val="{{ false }}"><div onClick="{{ dlgClose }}" aria-hidden="true" data-role="dialog-scrim" style="position: fixed; inset: 0; z-index: 31; '
                'background: color-mix(in srgb, var(--ground) 62%%, transparent); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px)"></div>'
                '<section id="%s" data-tour="%s" ref="{{ setDlg }}" role="dialog" aria-modal="true" aria-labelledby="%s-title" style="position: fixed; z-index: 32; top: 50%%; left: 50%%; '
                'transform: translate(-50%%, -50%%); width: 600px; max-width: calc(100vw - 48px); max-height: calc(100vh - 40px); overflow-y: auto; box-sizing: border-box; padding: 20px 24px 18px; '
                'display: flex; flex-direction: column; gap: 12px; background: var(--surface); border: 1px solid var(--line); border-radius: 20px; '
                'box-shadow: 0 16px 48px color-mix(in srgb, var(--ink) 18%%, transparent)">'
                '<div style="display: flex; align-items: center; gap: 10px">%s<h2 id="%s-title" style="margin: 0; font-size: 18px; font-weight: 600">%s</h2><div style="flex-grow: 1"></div>%s</div>'
                '%s<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding-top: 10px; border-top: 1px solid var(--line)">%s</div></section></sc-if>'
                % (cond, did, did, did, sicon(icon_key, 20), did, title, icon_button(ICONS["close"], "Close: " + title, "dlgClose"), inner, foot))
    newdlg = dlg("dlgNew", "project-new", "New project", "project",
                 '<sc-if value="{{ nfFile }}" hint-placeholder-val="{{ false }}">'
                 + dfield("Project file", "pn-file", "nfFilePath", "nfFileIn", "nfFileInv", "nfFileErr", "nfFileErrOn", ph="/path/to/project.json") + '</sc-if>'
                 + '<div style="display: flex; flex-wrap: wrap; gap: 12px"><div style="flex: 1 1 180px; min-width: 0">'
                 + dfield("Name", "pn-name", "nfName", "nfNameIn", "nfNameInv", "nfNameErr", "nfNameErrOn", mono=False, ph="name", tour=True) + '</div>'
                 '<div style="flex: 2 1 280px; min-width: 0">' + dfield("Path", "pn-path", "nfParent", "nfParentIn", "nfPathInv", "nfPathErr", "nfPathErrOn", ph="/path/where/it/is/created", tour=True) + '</div></div>'
                 + dirlist("nfDirs", "pn-dirs")
                 + '<sc-if value="{{ authorOn }}" hint-placeholder-val="{{ false }}"><p style="margin: 0; font-size: 12px; color: var(--muted)">Illustrative list: in the application the tool&rsquo;s '
                 'server lists the folders.</p></sc-if>'
                 '<p data-tour="pn-will" style="margin: 0; display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 8px; font-size: 12px"><span style="color: var(--muted)">Creates</span>'
                 '<code style="font-family: ' + G.MONO + '; font-size: 12px; overflow-wrap: anywhere">{{ nfWill }}</code></p>'
                 '<div data-tour="pn-optional" style="display: flex; flex-direction: column; gap: 12px; padding-top: 10px; border-top: 1px solid var(--line)">'
                 + srclist("srcNR", "Recordings", "srec", compact=True).replace('<span style="font-size: 12px; color: var(--muted)">{{ srcNR.count }}</span>',
                                                                              ftag("optional, can be set later"))
                 + srclist("srcNS", "Simulations", "sfold", compact=True).replace('<span style="font-size: 12px; color: var(--muted)">{{ srcNS.count }}</span>',
                                                                                 ftag("optional, can be set later"))
                 + dfield("Model file", "pn-model", "nfModel", "nfModelIn", "false", "nfModel", "false", tag="optional, can be set later", ph="/path/to/model.sbibundle")
                 + '<div data-display="The cluster&rsquo;s route: a choice of the dialog" style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px">'
                 '<span style="font-size: 13px; font-weight: 600">Route</span>' + ftag("optional, can be set later") + seg("nfRoutes", "nr", "Route") + '</div></div>',
                 '<sc-if value="{{ nfFirstOn }}" hint-placeholder-val="{{ false }}"><p role="alert" data-role="pn-first" style="margin: 0; font-size: 12px; color: var(--flag)">{{ nfFirst }}</p></sc-if>'
                 '<div style="flex-grow: 1"></div>' + text_button("Cancel", "dlgClose")
                 + '<span style="opacity: {{ createO }}">' + text_button("Create", "createGo", primary=True, tour="pn-create", extra=' id="pn-create" aria-disabled="{{ nfDis }}"') + '</span>')
    opendlg = dlg("dlgOpen", "project-openexisting", "Open a project", "folder",
                  dfield("Folder of the project", "po-path", "ofPath", "ofPathIn", "ofInv", "ofErr", "ofErrOn", ph="/path/to/project-folder")
                  + dirlist("ofDirs", "po-dirs")
                  + '<sc-if value="{{ authorOn }}" hint-placeholder-val="{{ false }}"><p style="margin: 0; font-size: 12px; color: var(--muted)">Illustrative list: in the application the tool&rsquo;s '
                  'server lists the folders.</p></sc-if>'
                  '<sc-if value="{{ ofNoPf }}" hint-placeholder-val="{{ false }}"><div data-tour="po-offer" style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px">'
                  + text_button("New project from a project file", "fromFile", extra=' data-role="po-fromfile"') + '</div></sc-if>',
                  '<div style="flex-grow: 1"></div>' + text_button("Cancel", "dlgClose")
                  + '<span style="opacity: {{ openO }}">' + text_button("Open", "openGo", primary=True, extra=' data-role="po-open" aria-disabled="{{ ofDis }}"') + '</span>')
    # no project open (V16.5e): in the place of the flow, the two actions and the recent projects; no step
    def bigaction(key, label, handler, tour):
        return ('<button type="button" data-role="%s" onClick="{{ %s }}" class="lcard" style="flex: none; width: 210px; min-height: 120px; box-sizing: border-box; padding: 18px; '
                'border: 1.5px solid var(--line); border-radius: 20px; background: transparent; color: var(--ink); cursor: pointer; font-family: %s; font-size: 16px; font-weight: 600; '
                'display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px"><span aria-hidden="true" style="width: 52px; height: 52px; border-radius: 50%%; '
                'border: 2px solid var(--accent); color: var(--accent); display: flex; align-items: center; justify-content: center">%s</span>%s</button>' % (tour, handler, G.SANS, sicon(key, 26, 1.4), label))
    noproj = ('<sc-if value="{{ noProj }}" hint-placeholder-val="{{ false }}"><section data-tour="no-project" aria-label="No project open" style="box-sizing: border-box; min-height: calc(100vh - 62px); '
              'padding: 40px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 30px">'
              '<div style="display: flex; flex-wrap: wrap; justify-content: center; gap: 20px">' + bigaction("add", "New project", "openNew", "np-new") + bigaction("folder", "Open a project", "openOpen", "np-open") + '</div>'
              '<sc-if value="{{ recentOn }}" hint-placeholder-val="{{ true }}"><div data-tour="np-recent" style="width: 440px; max-width: 100%; display: flex; flex-direction: column; gap: 2px">'
              + mlabel("Recent") + '<sc-for list="{{ recentRows }}" as="rp" hint-placeholder-count="2">'
              '<button type="button" onClick="{{ rp.pick }}" class="ib" style="' + rowbtn + '; border-radius: 14px; padding: 4px 12px; border-top: 1px solid var(--line)">'
              + sicon("folder") + '<span style="min-width: 0; display: flex; flex-direction: column"><span>{{ rp.name }}</span>'
              '<span style="font-family: ' + G.MONO + '; font-size: 11px; color: var(--muted); overflow-wrap: anywhere">{{ rp.dir }}</span></span></button></sc-for></div></sc-if></section></sc-if>')
    tours = ('<aside class="menu" data-tour="tour-list" aria-label="Tutorials" aria-hidden="{{ tlHidden }}" style="position: fixed; top: 61px; right: 0; bottom: 0; '
             'width: 360px; max-width: 92%; z-index: 8; box-sizing: border-box; overflow-y: auto; padding: 22px 26px 28px; background: var(--surface); '
             'border-left: 1px solid var(--line); transform: translateX({{ tlX }}); opacity: {{ tlO }}; visibility: {{ tlVis }}; transition: transform .35s cubic-bezier(.2,.7,.2,1), opacity .35s ease, visibility .35s; display: flex; flex-direction: column; gap: 10px">'
             '<div style="display: flex; align-items: center"><h2 style="margin: 0; font-size: 18px; font-weight: 600">Tutorials</h2>'
             '<div style="flex-grow: 1"></div>' + icon_button(ICONS["close"], "Close the tutorials", "closeTours") + '</div>'
             + G.t("{{ tourData }}", 13, "muted")
             + G.t("The texts follow your layer, set in the settings.", 12, "muted")
             + '<sc-for list="{{ tourItems }}" as="tu" hint-placeholder-count="13">'
             '<button type="button" onClick="{{ tu.pick }}" class="ib" style="min-height: 44px; width: 100%; padding: 10px 12px; background: transparent; '
             'border: none; border-top: 1px solid var(--line); cursor: pointer; text-align: left; font-family: ' + G.SANS + '; color: var(--ink); '
             'display: flex; flex-direction: column; gap: 2px">'
             '<span style="font-size: 14px; font-weight: 600">{{ tu.title }}</span>'
             '<span style="font-size: 13px; line-height: 1.45; color: var(--muted)">{{ tu.about }}</span>'
             '<span style="font-size: 12px; color: var(--muted)">{{ tu.minutes }} &middot; {{ tu.steps }}</span></button></sc-for></aside>')
    if KIT_LOOK:   # V19 (item 3): the tutorials' list is the kit's (kitTourList, mounted into the ref) in the kit's floating box at the right
        tours = ('<aside class="kt-pop" data-tour="tour-list" aria-label="Tutorials" aria-hidden="{{ tlHidden }}" style="position: fixed; top: 54px; right: 8px; '
                 'width: 360px; max-width: calc(100vw - 16px); max-height: calc(100vh - 62px); transform: translateX({{ tlX }}); opacity: {{ tlO }}; visibility: {{ tlVis }}; '
                 'transition: transform .35s cubic-bezier(.2,.7,.2,1), opacity .35s ease, visibility .35s">'
                 '<div class="kt-poph"><span class="kt-popt" role="heading" aria-level="2">Tutorials</span><span class="kt-grow"></span>'
                 '<button type="button" onClick="{{ closeTours }}" aria-label="Close the tutorials" title="Close" class="kt-ib">' + KIT_CLOSE_ICON + '</button></div>'
                 '<p class="kt-note">{{ tourData }}</p><p class="kt-note">The texts follow your layer, set in the settings.</p>'
                 '<div ref="{{ setKitTours }}"></div></aside>')
    seg_render = ('<sc-for list="{{ xs.segs }}" as="sg" hint-placeholder-count="1"><sc-if value="{{ sg.pl }}" hint-placeholder-val="{{ true }}">{{ sg.t }}</sc-if>'
                  '<sc-if value="{{ sg.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ sg.t }}</sub></sc-if>'
                  '<sc-if value="{{ sg.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ sg.t }}</sup></sc-if></sc-for>')
    inspector = ('<aside class="menu" data-tour="explain-panel" aria-label="Explanation" aria-hidden="{{ exHidden }}" style="position: fixed; top: 61px; right: 0; bottom: 0; '
                 'width: 380px; max-width: 92%; z-index: 8; box-sizing: border-box; overflow-y: auto; padding: 22px 26px 28px; background: var(--surface); '
                 'border-left: 1px solid var(--line); transform: translateX({{ exX }}); opacity: {{ exO }}; visibility: {{ exVis }}; transition: transform .35s cubic-bezier(.2,.7,.2,1), opacity .35s ease, visibility .35s; display: flex; flex-direction: column; gap: 10px">'
                 '<div style="display: flex; align-items: center"><h2 aria-label="{{ exNamePlain }}" style="margin: 0; font-size: 18px; font-weight: 600">' + segs_markup("exNameSegs", "hs") + '</h2>'
                 '<div style="flex-grow: 1"></div>' + icon_button(ICONS["close"], "Close the explanation", "closeEx", tour="explain-close") + '</div>'
                 + G.t("{{ exUnit }}", 12, "muted") + G.t("{{ exLayer }}", 12, "muted")
                 + '<sc-for list="{{ exSecs }}" as="xs" hint-placeholder-count="4"><div style="padding-top: 8px; border-top: 1px solid var(--line)">'
                 '<p style="margin: 0 0 4px; font-size: 11px; color: var(--muted)">{{ xs.label }}</p>'
                 '<p style="margin: 0; font-size: 14px; line-height: 1.55">' + seg_render + '</p></div></sc-for></aside>')
    if KIT_LOOK:   # V19 (ruling 2 of 2026-12-13): the explanation in the kit's floating box (kt-pop) at the right, its head kt-poph; same content
        inspector = ('<aside class="kt-pop" data-tour="explain-panel" aria-label="Explanation" aria-hidden="{{ exHidden }}" style="position: fixed; top: 54px; right: 8px; '
                     'width: 380px; max-width: calc(100vw - 16px); max-height: calc(100vh - 62px); transform: translateX({{ exX }}); opacity: {{ exO }}; visibility: {{ exVis }}; '
                     'transition: transform .35s cubic-bezier(.2,.7,.2,1), opacity .35s ease, visibility .35s">'
                     '<div class="kt-poph"><span class="kt-popt" role="heading" aria-level="2" aria-label="{{ exNamePlain }}">' + segs_markup("exNameSegs", "hs") + '</span><span class="kt-grow"></span>'
                     '<button type="button" onClick="{{ closeEx }}" data-tour="explain-close" aria-label="Close the explanation" title="Close" class="kt-ib">' + KIT_CLOSE_ICON + '</button></div>'
                     '<p class="kt-note">{{ exUnit }}</p><p class="kt-note">{{ exLayer }}</p>'
                     '<sc-for list="{{ exSecs }}" as="xs" hint-placeholder-count="4"><div><p class="kt-dl">{{ xs.label }}</p><p class="kt-dp">' + seg_render + '</p></div></sc-for></aside>')
    pfpanel = ('<aside class="menu" data-tour="pf-panel" aria-label="Project file" aria-hidden="{{ pfHidden }}" style="position: fixed; top: 61px; right: 0; bottom: 0; '
               'width: 360px; max-width: 92%; z-index: 8; box-sizing: border-box; overflow-y: auto; padding: 22px 26px 28px; background: var(--surface); '
               'border-left: 1px solid var(--line); transform: translateX({{ pfX }}); opacity: {{ pfO }}; visibility: {{ pfVis }}; transition: transform .35s cubic-bezier(.2,.7,.2,1), opacity .35s ease, visibility .35s; display: flex; flex-direction: column; gap: 10px">'
               '<div style="display: flex; align-items: center"><h2 style="margin: 0; font-size: 18px; font-weight: 600">Project file</h2>'
               '<div style="flex-grow: 1"></div>' + icon_button(ICONS["close"], "Close the project file", "closePf", tour="pf-close") + '</div>'
               # D-242 (V16.5f): where the file is, the project folder's tree, then the file growing as each step writes its part. The
               # switch "I already have a project file" has moved to Open a project (V16.5c)
               + '<div data-tour="pf-where" data-param="config_file" style="display: flex; align-items: center; gap: 8px"><div style="flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; gap: 2px">'
               '<span style="font-size: 11px; color: var(--muted)">File</span>'
               '<code style="font-family: ' + G.MONO + '; font-size: 12px; overflow-wrap: anywhere">{{ pfPath }}</code></div>' + ibtn("exCfg", "Explain: project file", "config_file") + '</div>'
               '<div data-tour="pf-tree" style="display: flex; flex-direction: column; gap: 0">'
               '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px"><span style="font-size: 11px; color: var(--muted)">'
               'The project&rsquo;s folder</span><span style="padding: 0 6px; border: 1px solid var(--line); border-radius: 8px; font-size: 11px; color: var(--muted)">folder names proposed</span>'
               '<div style="flex-grow: 1"></div>' + infop("infoPj") + '</div>' + infotext("infoPj")
               + '<p style="margin: 4px 0 2px; font-family: ' + G.MONO + '; font-size: 12px; font-weight: 600; overflow-wrap: anywhere">{{ projDir }}</p>'
               '<sc-for list="{{ ptree }}" as="pt3" hint-placeholder-count="8"><div role="treeitem" style="display: flex; flex-direction: column; padding: 3px 0 3px 18px; border-left: 1px solid var(--line)">'
               '<code style="font-family: ' + G.MONO + '; font-size: 12px">{{ pt3.name }}</code><span style="font-size: 11px; color: var(--muted)">{{ pt3.what }}</span></div></sc-for>'
               '<p style="margin: 4px 0 0; font-size: 11px; color: var(--muted)">&lt;label&gt;: {{ plabels }}</p></div>'
               '<sc-if value="{{ lvlKeys }}" hint-placeholder-val="{{ false }}"><div data-role="pf-keys" style="display: flex; flex-direction: column; gap: 2px">'
               '<span style="font-size: 11px; color: var(--muted)">Proposed keys</span>'
               '<sc-for list="{{ proposedRows }}" as="pk2" hint-placeholder-count="6"><code style="font-family: ' + G.MONO + '; font-size: 11px">{{ pk2.k }}</code></sc-for></div></sc-if>'
               + '<p data-role="pf-parts" style="margin: 0; font-size: 14px; font-weight: 600">{{ pfCount }}</p>'
               '<sc-for list="{{ pfParts }}" as="pp" hint-placeholder-count="5"><div style="display: flex; align-items: center; gap: 12px; min-height: 44px; padding: 6px 0; box-sizing: border-box; '
               'border-top: 1px solid var(--line); opacity: {{ pp.o }}"><span aria-hidden="true" class="dot" style="flex: none; width: 10px; height: 10px; border-radius: 50%; '
               'border: 1.5px solid var(--accent); background: {{ pp.mark }}"></span><span style="flex: 1 1 auto"><span style="display: block; font-size: 14px; font-weight: 600">{{ pp.label }}</span>'
               '<span style="display: block; font-size: 12px; color: var(--muted)">{{ pp.from }}</span></span><span style="font-size: 12px">{{ pp.state }}</span></div></sc-for>'
               + G.t("In the Run step, the route The HPC shows the file itself.", 12, "muted") + '</aside>')
    ring = ('<div class="tring" aria-hidden="true" style="display: {{ ringD }}; position: absolute; z-index: 30; left: {{ ringL }}px; top: {{ ringT }}px; '
            'width: {{ ringW }}px; height: {{ ringH }}px; box-sizing: border-box; border: 2px solid var(--accent); border-radius: 16px; pointer-events: none; '
            'box-shadow: 0 0 0 4px color-mix(in srgb, var(--accent) 22%, transparent)"></div>')
    coach = ('<section class="coach" role="dialog" aria-label="Tutorial" aria-hidden="{{ tcHidden }}" style="display: {{ tcD }}; position: fixed; z-index: 40; '
             'left: {{ cardL }}; right: {{ cardR }}; top: {{ cardT }}; bottom: {{ cardB }}; width: 380px; max-width: calc(100vw - 40px); box-sizing: border-box; '
             'flex-direction: column; gap: 8px; padding: 18px 20px 16px; border: 1px solid var(--line); border-radius: 20px; '
             'background: color-mix(in srgb, var(--surface) 84%, transparent); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px); '
             'box-shadow: 0 12px 40px color-mix(in srgb, var(--ink) 16%, transparent)">'
             '<p style="margin: 0; font-size: 11px; color: var(--muted)">{{ tcTitle }} &middot; step {{ tcCount }}</p>'
             '<h2 style="margin: 0; font-size: 17px; font-weight: 600; letter-spacing: -0.01em">{{ tcStep }}</h2>'
             '<p style="margin: 0; font-size: 14px; line-height: 1.55">{{ tcText }}</p>'
             '<p style="margin: 0; font-size: 12px; color: var(--muted)">{{ tcLayer }} level of detail</p>'
             '<sc-if value="{{ tcMissOn }}" hint-placeholder-val="{{ false }}"><p role="alert" data-role="tour-missing" style="margin: 0; font-size: 12px; color: var(--flag)">{{ tcMiss }}</p></sc-if>'
             '<p style="display: {{ tcWaitD }}; margin: 0; font-size: 13px; font-weight: 600; color: var(--flag)">waiting for you</p>'
             '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 4px">'
             '<div style="display: {{ tcDoD }}">' + text_button("Do it for me", "tcDo", primary=True) + '</div>'
             '<span style="opacity: {{ tcBackO }}">' + text_button("Back", "tcBack") + '</span>'
             '<span style="opacity: {{ tcNextO }}">' + text_button("{{ tcNextLabel }}", "tcNext", extra=' aria-disabled="{{ tcNextDis }}"') + '</span>'
             '<div style="flex-grow: 1"></div>' + text_button("End", "tcEnd") + '</div></section>')

    def prev(hole):
        return ('<svg aria-hidden="true" viewBox="0 0 60 34" style="display: block; width: 100%; height: auto; border-radius: 8px; background: var(--ground)">'
                '<path d="{{ ' + hole + ' }}" fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round" stroke-linejoin="round" opacity="0.85"/></svg>')
    card = ('box-sizing: border-box; padding: 10px; border: 1px solid var(--line); border-radius: 14px; background: var(--surface); '
            'font-family: ' + G.SANS + '; color: var(--ink); cursor: grab')
    layoutwin = ('<section class="laywin" role="dialog" aria-label="Layouts" aria-hidden="{{ layHidden }}" style="position: absolute; inset: 0; z-index: 9; '
                 'box-sizing: border-box; display: flex; flex-direction: column; background: var(--ground); opacity: {{ layO }}; pointer-events: {{ layPE }}; '
                 'transform: {{ layY }}; transform-origin: 50% 0">'
                 '<header style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 20px; padding: 14px 40px; border-bottom: 1px solid var(--line)">'
                 + disc(ICONS["layout"], 40, "surface")
                 + '<div><h2 style="margin: 0; font-size: 20px; font-weight: 600; letter-spacing: -0.01em">Layouts</h2>'
                 '<p style="margin: 0; font-size: 13px; color: var(--muted)">{{ wfName }}</p></div><div style="flex-grow: 1"></div>'
                 + text_button("Done", "closeLayout", primary=True, tour="lay-done") + '</header>'
                 '<div style="flex: 1 1 auto; min-height: 0; display: flex; flex-wrap: wrap; gap: 0">'
                 # the steps of the workflow
                 '<nav aria-label="Steps" data-tour="lay-steps" style="flex: 0 1 240px; min-width: 0; box-sizing: border-box; padding: 24px 16px 24px 40px; display: flex; '
                 'flex-direction: column; gap: 2px; border-right: 1px solid var(--line)">'
                 '<sc-for list="{{ laySteps }}" as="lt" hint-placeholder-count="7">'
                 '<button type="button" onClick="{{ lt.pick }}" class="ib" style="' + rowbtn + '; padding: 4px 8px; border-radius: 26px; background: {{ lt.bg }}">'
                 '<span aria-hidden="true" style="flex: none; width: 36px; height: 36px; border-radius: 50%; border: 1.5px solid {{ lt.mark }}; display: flex; '
                 'align-items: center; justify-content: center"><svg viewBox="0 0 20 20" style="width: 18px; height: 18px; display: block">'
                 '<path d="{{ lt.icon }}" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
                 '<span style="flex: 1 1 auto; font-weight: {{ lt.weight }}">{{ lt.label }}</span>'
                 '<span style="font-size: 11px; color: var(--muted)">{{ lt.custom }}</span></button></sc-for></nav>'
                 # the chosen step's layout: the drop zone
                 '<div onDragOver="{{ allow }}" onDrop="{{ dropZone }}" style="flex: 999 1 420px; min-width: 0; box-sizing: border-box; padding: 24px 32px; '
                 'display: flex; flex-direction: column; gap: 14px">'
                 '<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 16px"><h3 style="margin: 0; font-size: 26px; font-weight: 600; '
                 'letter-spacing: -0.01em">{{ layTitle }}</h3><div style="flex-grow: 1"></div>' + text_button("Back to the preset", "resetLay", tour="lay-reset") + '</div>'
                 + G.t("Drag an element here from the right. Drag a card onto another to place it before it.", 13, "muted")
                 + '<div data-tour="lay-placed" style="display: flex; flex-direction: column; gap: 12px">'
                 '<sc-for list="{{ layPlaced }}" as="lp" hint-placeholder-count="3">'
                 '<div class="lcard" draggable="true" onDragStart="{{ lp.start }}" onDragEnd="{{ lp.end }}" onDragOver="{{ allow }}" onDrop="{{ lp.drop }}" '
                 'style="' + card + '; display: flex; align-items: center; gap: 16px; opacity: {{ lp.o }}">'
                 '<span style="flex: none; width: 22px; text-align: center; font-size: 13px; color: var(--muted)">{{ lp.num }}</span>'
                 '<div style="flex: 0 0 132px">' + prev("lp.prev") + '</div>'
                 '<span style="flex: 1 1 auto; font-size: 15px; font-weight: 600">{{ lp.label }}</span>'
                 '<span style="opacity: {{ lp.upO }}">' + icon_button(ICONS["up"], "Move up", "lp.up") + '</span>'
                 + icon_button(ICONS["remove"], "Remove from this step", "lp.remove") + '</div></sc-for></div>'
                 '<div style="display: {{ layEmpty }}; padding: 40px 16px; text-align: center; border: 1px dashed var(--muted); border-radius: 14px; '
                 'font-size: 14px; color: var(--muted)">Nothing here yet. Drag an element in.</div></div>'
                 # the lateral menu of elements, each with its preview
                 '<aside aria-label="Elements" data-tour="lay-palette" style="flex: 0 1 280px; min-width: 0; box-sizing: border-box; padding: 24px 40px 24px 20px; display: flex; '
                 'flex-direction: column; gap: 12px; border-left: 1px solid var(--line); overflow-y: auto">' + G.label("Elements for this step")
                 + '<sc-for list="{{ layPalette }}" as="le" hint-placeholder-count="3">'
                 '<button type="button" class="lcard" draggable="true" onDragStart="{{ le.start }}" onDragEnd="{{ le.end }}" onClick="{{ le.pick }}" '
                 'aria-pressed="{{ le.pressed }}" style="' + card + '; width: 100%; text-align: left; display: flex; flex-direction: column; gap: 8px; opacity: {{ le.o }}">'
                 + prev("le.prev") + '<span style="font-size: 14px; font-weight: 600">{{ le.label }}</span>'
                 '<span style="font-size: 12px; color: var(--muted)">{{ le.note }}</span></button></sc-for></aside></div></section>')
    cardb = ('box-sizing: border-box; padding: 12px; border: 1px solid var(--line); border-radius: 16px; background: var(--ground); color: var(--ink); '
             'font-family: ' + G.SANS + '; cursor: pointer; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; gap: 6px')
    scn = ('position: absolute; inset: 0; box-sizing: border-box; padding: 26px 28px; display: flex; align-items: center; justify-content: center; ')

    def small(text, hole=False):
        return '<span style="font-size: 11px; color: var(--muted); white-space: nowrap">' + text + '</span>'
    arrow = '<span aria-hidden="true" class="arr" style="flex: none; width: 22px; height: 1px; background: var(--muted)"></span>'
    scene_top = ('<div class="scene stop" style="' + scn + 'gap: 12px; opacity: {{ tO }}; transform: scale({{ tS }}); transform-origin: {{ tOr }}; pointer-events: {{ tPE }}">'
                 '<div style="display: flex; flex-direction: column; align-items: center; gap: 6px"><svg aria-hidden="true" viewBox="0 0 70 40" style="width: 70px; height: 40px">'
                 '<path d="M2 30c6 0 6-4 10-4s4-18 8-18 4 20 8 20 6-6 10-6 4-10 8-10 4 16 8 16 6-2 14-2" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>'
                 '<span style="font-size: 13px; font-weight: 600">window x</span>' + small("{{ winBins }}") + '</div>' + arrow
                 + '<button type="button" class="lcard" onClick="{{ goEnc }}" style="' + cardb + '"><span style="font-size: 14px; font-weight: 600">Encoder</span>'
                 '<span style="display: flex; align-items: flex-end; height: 120px">'
                 '<span style="width: 8px; height: {{ stemH }}%; background: var(--mark); border-radius: 2px"></span>'
                 '<sc-for list="{{ encBars }}" as="eb" hint-placeholder-count="16">'
                 '<span class="bar" style="width: {{ eb.w }}px; height: {{ eb.h }}%; margin-left: {{ eb.gap }}px; background: var(--accent); border-radius: 1px"></span></sc-for>'
                 '<span style="width: 0; height: 0; margin-left: 5px; border-top: 36px solid transparent; border-bottom: 36px solid transparent; border-left: 16px solid var(--mark); align-self: center"></span>'
                 '</span>' + small("{{ encSummary }}") + '</button>' + arrow
                 + '<div style="display: flex; flex-direction: column; align-items: center; gap: 6px"><span style="display: flex; flex-direction: column; gap: 2px">'
                 '<sc-for list="{{ zDots }}" as="zd" hint-placeholder-count="16"><span class="bar" style="width: 6px; height: 6px; border-radius: 50%; background: var(--ink)"></span></sc-for>'
                 '</span>' + small("{{ zText }}") + '</div>' + arrow
                 + '<button type="button" class="lcard" onClick="{{ goFlow }}" style="' + cardb + '"><span style="font-size: 14px; font-weight: 600">Flow</span>'
                 '<span style="display: flex; align-items: center; gap: 3px; height: 120px"><sc-for list="{{ flowTiles }}" as="ft" hint-placeholder-count="6">'
                 '<span class="bar" style="width: 14px; height: 64px; border: 1.5px solid var(--accent); border-radius: 7px; box-sizing: border-box"></span></sc-for></span>'
                 + small("{{ flowSummary }}") + '</button>' + arrow
                 + '<div style="display: flex; flex-direction: column; align-items: center; gap: 6px"><svg aria-hidden="true" viewBox="0 0 70 40" style="width: 70px; height: 40px">'
                 '<path d="M2 36h66M4 36c16 0 14-30 26-30s8 22 16 22 6-8 10-8 6 16 10 16" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>'
                 '<span style="font-size: 13px; font-weight: 600">posterior</span>' + small("over the parameters") + '</div></div>')
    scene_enc = ('<div class="scene" style="' + scn + 'align-items: flex-end; gap: 8px; padding-bottom: 46px; opacity: {{ eO }}; transform: scale({{ eS }}); transform-origin: {{ eOr }}; '
                 'pointer-events: {{ ePE }}">'
                 '<button type="button" class="lcard" onClick="{{ goStem }}" style="' + cardb + '; flex: 0 0 76px; height: 96px"><span style="font-size: 13px; font-weight: 600">Stem</span>'
                 + small("{{ stemText }}") + '</button>'
                 '<sc-for list="{{ encStages }}" as="es" hint-placeholder-count="5">'
                 '<button type="button" class="lcard bar" onClick="{{ es.pick }}" style="' + cardb + '; flex: {{ es.grow }} 1 44px; min-width: 44px; height: {{ es.h }}px; padding: 8px 4px; '
                 'border-color: var(--accent)"><span style="font-size: 12px; font-weight: 600; white-space: nowrap">{{ es.label }}</span>'
                 + small("{{ es.l1 }}") + small("{{ es.l2 }}") + small("{{ es.l3 }}") + '</button></sc-for>'
                 '<button type="button" class="lcard" onClick="{{ goHead }}" style="' + cardb + '; flex: 0 0 86px; height: 96px"><span style="font-size: 13px; font-weight: 600">Head</span>'
                 + small("{{ headText }}") + '</button></div>')
    scene_flow = ('<div class="scene" style="' + scn + 'flex-direction: column; gap: 18px; opacity: {{ fO }}; transform: scale({{ fS }}); transform-origin: {{ fOr }}; pointer-events: {{ fPE }}">'
                  + G.t("Every transform also reads z, the encoder&rsquo;s numbers.", 13, "muted")
                  + '<div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 8px">'
                  '<span style="padding: 10px 12px; border: 1px solid var(--line); border-radius: 12px; font-size: 13px; text-align: center">parameters<br>'
                  + small("mapped to an unbounded space") + '</span>' + arrow
                  + '<sc-for list="{{ flowTiles }}" as="ft" hint-placeholder-count="6">'
                  '<button type="button" class="lcard bar" onClick="{{ ft.pick }}" aria-label="Transform {{ ft.num }}" style="' + cardb + '; width: 44px; height: 110px; justify-content: center; '
                  'border-color: var(--accent)"><svg aria-hidden="true" viewBox="0 0 20 20" style="width: 20px; height: 20px"><path d="M3 17c5 0 3-7 7-7s2-7 7-7" fill="none" '
                  'stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg><span style="font-size: 12px; font-weight: 600">{{ ft.num }}</span></button></sc-for>'
                  + arrow + '<span style="padding: 10px 12px; border: 1px solid var(--line); border-radius: 12px; font-size: 13px; text-align: center">noise<br>'
                  + small("standard normal") + '</span></div>'
                  + G.t("Left to right gives the density of a parameter vector; right to left draws samples.", 13, "muted") + '</div>')
    scene_parts = ('<div class="scene" style="' + scn + 'flex-direction: column; gap: 12px; opacity: {{ pO }}; transform: scale({{ pS }}); pointer-events: {{ pPE }}">'
                   '<span style="font-size: 18px; font-weight: 600">{{ partsTitle }}</span>'
                   '<div style="display: {{ dShort }}; align-self: stretch; margin: 0 6%; padding-top: 4px; text-align: center"><span style="font-size: 12px; color: var(--muted)">{{ shortcut }}</span>'
                   '<div aria-hidden="true" style="height: 12px; margin-top: 4px; border: 1px dashed var(--muted); border-bottom: none; border-radius: 12px 12px 0 0"></div></div>'
                   '<div style="display: flex; flex-wrap: wrap; align-items: stretch; justify-content: center; gap: 6px">'
                   '<sc-for list="{{ partItems }}" as="pt" hint-placeholder-count="6">'
                   '<button type="button" class="lcard bar" onClick="{{ pt.pick }}" style="' + cardb + '; justify-content: center; min-width: 84px; max-width: 150px; padding: 12px 8px; '
                   'border-color: {{ pt.border }}"><span style="font-size: 13px; font-weight: 600">{{ pt.label }}</span>'
                   '<span style="font-size: 11px; line-height: 1.35; color: var(--muted)">{{ pt.sub }}</span></button></sc-for></div>'
                   '<span style="max-width: 720px; font-size: 13px; line-height: 1.5; color: var(--muted); text-align: center">{{ partsNote }}</span></div>')
    sbtn = ('width: 32px; height: 32px; padding: 0; border: 1px solid var(--line); border-radius: 50%; background: transparent; color: var(--ink); cursor: pointer; '
            'font-family: ' + G.SANS + '; font-size: 16px; line-height: 1')

    def infocol(label, hole, disp=None):
        return ('<div style="flex: 1 1 220px; min-width: 0' + ('; display: {{ ' + disp + ' }}' if disp else '') + '">'
                '<p style="margin: 0 0 4px; font-size: 11px; color: var(--muted)">' + label + '</p>'
                '<p class="fade" style="margin: 0; font-size: 14px; line-height: 1.55">{{ ' + hole + ' }}</p></div>')
    def fxblock(title, lst, tour):
        return ('<div data-tour="%s" style="flex: 1 1 260px; min-width: 0; display: flex; flex-direction: column">'
                '<p style="margin: 0 0 4px; font-size: 14px; font-weight: 600">%s</p>'
                '<sc-for list="{{ %s }}" as="fr" hint-placeholder-count="6">'
                '<sc-if value="{{ fr.exOn }}" hint-placeholder-val="{{ true }}">%s</sc-if>'
                '<sc-if value="{{ fr.exOn }}" hint-placeholder-val="{{ true }}"></sc-if></sc-for></div>' % (tour, title, lst, "{{ROW_P}}")
                ).replace("{{ROW_P}}", fxbtn('data-param="{{ fr.id }}"')) .replace('<sc-if value="{{ fr.exOn }}" hint-placeholder-val="{{ true }}"></sc-if>',
                '<sc-if value="{{ fr.noEx }}" hint-placeholder-val="{{ false }}">' + fxbtn('data-display="{{ fr.label }}: a value of the configuration, read only"') + '</sc-if>')

    def fxbtn(attr):
        return ('<button type="button" %s onClick="{{ fr.pick }}" onMouseEnter="{{ fr.enter }}" onMouseLeave="{{ fr.leave }}" onFocus="{{ fr.enter }}" onBlur="{{ fr.leave }}" '
                'title="{{ fr.tip }}" class="ib" style="display: flex; align-items: baseline; gap: 8px; width: 100%%; min-height: 32px; padding: 2px 4px; border: none; '
                'border-radius: 8px; background: transparent; color: var(--ink); cursor: pointer; text-align: left; font-family: %s">'
                '<span style="flex: 1 1 auto; min-width: 0; font-size: 13px; font-weight: {{ fr.fxW }}">%s</span>'
                '<span style="flex: 0 1 auto; text-align: right; font-family: %s; font-size: 12px">{{ fr.value }}</span></button>'
                % (attr, G.SANS, segs_markup("fr.labelSegs", "fs2"), G.MONO))
    arch = ('<section data-tour="arch" style="order: {{ oArch }}; display: {{ dArch }}; flex-direction: column; gap: 16px">'
            '<div data-tour="arch-crumbs" style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 6px">'
            '<sc-for list="{{ crumbs }}" as="cr" hint-placeholder-count="2"><span aria-hidden="true" style="display: {{ cr.sep }}; color: var(--muted)">&rsaquo;</span>'
            '<button type="button" onClick="{{ cr.pick }}" class="ib" style="min-height: 44px; padding: 0 10px; border: none; border-radius: 22px; background: transparent; cursor: pointer; '
            'font-family: ' + G.SANS + '; font-size: 15px; font-weight: {{ cr.weight }}; color: var(--ink)">{{ cr.label }}</button></sc-for><div style="flex-grow: 1"></div>'
            '<div style="display: {{ dUp }}">' + text_button("Zoom out", "goUp") + '</div></div>'
            '<div style="display: flex; flex-wrap: wrap; gap: 20px 28px">'
            '<aside aria-label="Hyper-parameters" data-tour="arch-hp" style="flex: 0 1 270px; min-width: 0; display: flex; flex-direction: column; gap: 2px">'
            # a loaded model: its values, read only (the user, 2026-11-29 10:23), no stepper in any layer or workflow
            '<sc-if value="{{ valuesOn }}" hint-placeholder-val="{{ true }}">'
            '<sc-for list="{{ hpRows }}" as="hr" hint-placeholder-count="10">'
            '<p style="display: {{ hr.dHead }}; margin: 10px 0 2px; font-size: 11px; color: var(--muted)">{{ hr.head }}</p>'
            '<button type="button" data-param="{{ hr.id }}" onClick="{{ hr.pick }}" aria-pressed="{{ hr.pressed }}" title="Show its explanation" class="ib" '
            'style="display: flex; align-items: center; gap: 8px; width: 100%; min-height: 40px; padding: 0 4px; border: none; border-radius: 8px; background: transparent; '
            'color: var(--ink); cursor: pointer; text-align: left; font-family: ' + G.SANS + '"><span style="flex: 1 1 auto; font-size: 13px">{{ hr.label }}</span>'
            '<span style="flex: 0 0 auto; text-align: right; font-family: ' + G.MONO + '; font-size: 12px; color: {{ hr.vc }}">{{ hr.value }}</span></button></sc-for>'
            '<p style="margin: 14px 0 0; font-size: 12px; line-height: 1.5; color: var(--muted); display: {{ dSyn }}">Illustrative values: the synthetic project&rsquo;s '
            'networks were chosen by its search, and their settings are not shown here.</p></sc-if>'
            # D-232 (V3.4): where the architecture is searched and trained, the search's ranges, read only, grouped Encoder, Flow,
            # Training; Expert and Author add the loss terms, the GP and the tuner. No control changes them here
            '<sc-if value="{{ rangesOn }}" hint-placeholder-val="{{ false }}"><div data-tour="arch-ranges" style="display: flex; flex-direction: column; gap: 0">'
            '<p style="margin: 0; font-size: 14px; font-weight: 600">{{ rangesTitle }}</p>'
            '<sc-for list="{{ rangeRows }}" as="rr" hint-placeholder-count="13">'
            '<p style="display: {{ rr.dHead }}; margin: 12px 0 2px; font-size: 11px; color: var(--muted)">{{ rr.head }}</p>'
            '<p style="display: {{ rr.dSub }}; margin: 6px 0 0 4px; font-size: 12px; font-weight: 600; color: var(--muted)">{{ rr.sub }}</p>'
            '<button type="button" data-param="{{ rr.id }}" onClick="{{ rr.pick }}" aria-pressed="{{ rr.pressed }}" aria-label="{{ rr.plain }}: {{ rr.value }}, {{ rr.note }}. Show its explanation" '
            'class="ib" style="display: flex; flex-direction: column; align-items: stretch; gap: 0; width: 100%; min-height: 40px; padding: 3px 4px; border: none; border-radius: 8px; '
            'background: transparent; color: var(--ink); cursor: pointer; text-align: left; font-family: ' + G.SANS + '">'
            '<span style="display: flex; align-items: baseline; gap: 8px"><span style="flex: 1 1 auto; min-width: 0; font-size: 13px">' + segs_markup("rr.labelSegs", "rs")
            + '</span><span style="flex: 0 1 auto; text-align: right; font-family: ' + G.MONO + '; font-size: 12px; color: {{ rr.vc }}">{{ rr.value }}</span></span>'
            '<span style="font-size: 11px; line-height: 1.35; color: var(--muted)">{{ rr.note }}</span></button></sc-for>'
            '<sc-if value="{{ xpOn }}" hint-placeholder-val="{{ true }}"><p style="margin: 10px 0 0; font-size: 12px; line-height: 1.5; color: var(--muted)">{{ rangesNote }}</p></sc-if>'
            '</div></sc-if>'
            '<div style="display: flex; flex-direction: column; gap: 8px; margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--line)">'
            '<div style="display: {{ dArchLoaded }}"><p style="margin: 0 0 8px; font-size: 13px; line-height: 1.5">This model is loaded: it can be inspected, not changed.</p>'
            + link_button("Open the model builder (expert)", "Builder.dc.html", tour="arch-builder") + '</div>'
            '<div style="display: {{ dArchSetup }}"><p style="margin: 0 0 8px; font-size: 13px; line-height: 1.5">The search&rsquo;s ranges are set in the model builder, '
            'and only there.</p>'
            + link_button("Tune the search in the model builder", "Builder.dc.html", primary=True, tour="arch-tune") + '</div>'
            '<p style="margin: 0; font-size: 12px; line-height: 1.5; color: var(--muted)">This layout is the simple view of the model; the builder is the full, explorable one.</p>'
            '</div></aside>'
            '<div style="flex: 999 1 560px; min-width: 0; display: flex; flex-direction: column; gap: 16px">'
            '<div data-tour="arch-drawing" style="position: relative; height: 380px; overflow: hidden; border: 1px solid var(--line); border-radius: 20px; background: var(--surface)">'
            + scene_top + scene_enc + scene_flow + scene_parts + '</div>'
            '<sc-if value="{{ rangesOn }}" hint-placeholder-val="{{ false }}"><p style="margin: -6px 0 0; font-size: 12px; color: var(--muted)">{{ drawNote }}</p></sc-if>'
            '<div data-tour="arch-info" style="display: flex; flex-wrap: wrap; align-items: center; gap: 14px 28px">'
            '<h2 aria-label="{{ infoPlain }}" style="flex: 1 1 auto; margin: 0; font-size: 20px; font-weight: 600; letter-spacing: -0.01em">' + segs_markup("infoSegs", "is") + '</h2>'
            # the explanations of the selected part: shown or hidden by Explanations in the settings menu (D-232, V1; the user's
            # choice of 2026-11-29 10:18 moved there); title, drawing and numbers stay
            '<div style="flex: 1 1 100%; height: 0"></div>'
            '<sc-if value="{{ archExpOn }}" hint-placeholder-val="{{ true }}"><sc-if value="{{ archPartOn }}" hint-placeholder-val="{{ true }}">'
            + infocol("What it is", "infoWhat") + infocol("In this model", "infoHere", "dHere") + infocol("Why it is there", "infoWhy", "dWhy") + '</sc-if>'
            '<sc-if value="{{ archParamOn }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ archSecs }}" as="xs" hint-placeholder-count="4">'
            '<div style="flex: 1 1 220px; min-width: 0"><p style="margin: 0 0 4px; font-size: 11px; color: var(--muted)">{{ xs.label }}</p>'
            '<p class="fade" style="margin: 0; font-size: 14px; line-height: 1.55; overflow-wrap: anywhere">' + seg_render + '</p></div></sc-for></sc-if></sc-if></div>'
            '<sc-if value="{{ xpOn }}" hint-placeholder-val="{{ true }}">'
            + G.t("Click a part to go inside it; click a value or a range on the left for its explanation.", 12, "muted") + '</sc-if>'
            # D-236 (V6.5): the GP's search and the training, read only, from the configuration's keys; each computed number's
            # formula, and each row's key, on hover and focus
            + '<sc-if value="{{ rangesOn }}" hint-placeholder-val="{{ false }}"><div style="display: flex; flex-wrap: wrap; gap: 8px 40px; padding-top: 14px; border-top: 1px solid var(--line)">'
            + fxblock("The GP’s search", "gpRows", "arch-gp") + fxblock("Training", "trRows", "arch-training")
            + '<p id="arch-formula" role="status" aria-live="polite" style="flex: 1 1 100%; margin: 0; min-height: 20px; font-size: 13px">{{ fxLine }} '
            '<span style="display: block; font-family: ' + G.MONO + '; font-size: 11px; color: var(--muted)">{{ fxKey }}</span></p></div></sc-if>'
            + '</div></div></section>')
    # a folder or a file, named where it is used (D-206; D-232: no Load step): a card that names it, its "i", the listing
    def filecard(lst, var):
        return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1">' % (lst, var)
                + ('<div data-tour="{{ V.tour }}" data-param="{{ V.id }}" style="flex: 1 1 280px; min-width: 0; max-width: 560px; display: flex; flex-direction: column; gap: 8px">'
                   '<button type="button" class="lcard" onClick="{{ V.pick }}" aria-pressed="{{ V.pressed }}" style="min-height: 96px; box-sizing: border-box; padding: 16px 18px; '
                   'border: 1.5px {{ V.line }} var(--muted); border-radius: 20px; background: transparent; color: var(--ink); font-family: ' + G.SANS + '; cursor: pointer; text-align: left; '
                   'display: flex; flex-direction: column; gap: 6px"><span style="display: flex; align-items: center; gap: 10px">'
                   '<span aria-hidden="true" class="dot" style="width: 10px; height: 10px; border-radius: 50%; border: 1.5px solid var(--accent); background: {{ V.mark }}"></span>'
                   '<span style="font-size: 16px; font-weight: 600">{{ V.label }}</span><span style="font-size: 12px; color: var(--muted)">{{ V.kind }}</span></span>'
                   '<span style="font-size: 13px; line-height: 1.5; color: var(--muted)">{{ V.hint }}</span>'
                   '<span style="font-size: 13px; font-family: ' + G.MONO + '">{{ V.status }}</span></button>'
                   '<div style="display: flex; align-items: center; gap: 8px">' + ibtn("V.ex", "{{ V.exAria }}")
                   + '<span style="font-size: 12px; color: var(--muted)">{{ V.exLabel }}</span></div>'
                   '<sc-if value="{{ V.listOn }}" hint-placeholder-val="{{ false }}"><div style="padding: 10px 14px; border: 1px solid var(--line); border-radius: 14px">'
                   '<p style="margin: 0 0 6px; font-size: 12px; color: var(--muted)">{{ listNote }}</p>'
                   '<sc-for list="{{ V.list }}" as="lt" hint-placeholder-count="3"><p style="margin: 0; font-family: ' + G.MONO + '; font-size: 12px; line-height: 1.7; overflow-wrap: anywhere">{{ lt.t }}</p></sc-for>'
                   '</div></sc-if></div>').replace("V.", var + ".") + '</sc-for>')
    # the Results step (D-238, V9): the model file where the workflow loads one, then the three cards, each opening its layout
    results = ('<section data-tour="results" style="order: {{ oResults }}; display: {{ dResults }}; flex-direction: column; gap: 18px">'
               '<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 16px"><h1 style="margin: 0; font-size: 26px; font-weight: 600; letter-spacing: -0.01em">'
               'Results</h1><span style="font-size: 13px; color: var(--muted)">{{ resNote }}</span></div>'
               '<sc-if value="{{ modelFileOn }}" hint-placeholder-val="{{ true }}"><div style="display: flex; flex-wrap: wrap; gap: 18px">' + filecard("fileModel", "fm") + '</div></sc-if>'
               '<div data-tour="res-cards" style="display: flex; flex-wrap: wrap; gap: 18px"><sc-for list="{{ resCards }}" as="rc" hint-placeholder-count="3">'
               '<div data-tour="{{ rc.tour }}" style="flex: 1 1 260px; min-width: 0; box-sizing: border-box; padding: 20px; border: 1.5px solid var(--line); border-radius: 20px; '
               'display: flex; flex-direction: column; gap: 10px; opacity: {{ rc.o }}">'
               '<span style="display: flex; align-items: center; gap: 12px"><span aria-hidden="true" style="flex: none; width: 40px; height: 40px; border-radius: 50%; '
               'border: 1.5px solid var(--accent); display: flex; align-items: center; justify-content: center; color: var(--accent)"><svg viewBox="0 0 20 20" style="width: 22px; height: 22px">'
               '<path d="{{ rc.icon }}" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
               '<span style="font-size: 18px; font-weight: 600">{{ rc.name }}</span></span>'
               '<span style="font-size: 14px; line-height: 1.5">{{ rc.line }}</span>'
               '<span style="display: flex; align-items: center; gap: 6px; font-size: 13px"><span ref="{{ rc.setMark }}" data-mark="{{ rc.st }}" class="kt-tokens" style="display: inline-flex"></span><span>{{ rc.word }}</span></span>'
               '<sc-if value="{{ rc.waitsOn }}" hint-placeholder-val="{{ false }}"><span style="font-size: 13px; color: var(--muted)">{{ rc.waits }}</span></sc-if>'
               '<sc-if value="{{ rc.open }}" hint-placeholder-val="{{ true }}"><span><a href="{{ rc.href }}" class="ib" style="display: inline-flex; align-items: center; min-height: 44px; '
               'padding: 10px 20px; box-sizing: border-box; font-size: 14px; font-family: ' + G.SANS + '; border-radius: 22px; text-decoration: none; color: var(--ink); '
               'border: 1px solid var(--muted)">Open the layout</a></span></sc-if></div></sc-for></div>'
               '<sc-if value="{{ xpOn }}" hint-placeholder-val="{{ true }}">' + G.t("Each layout is its own screen, as the model builder and Processing are; "
               "the inference's span and draws are set in the Posteriors layout.", 12, "muted") + '</sc-if></section>')
    # the Processing step (D-232, V3.2): Recording, Regions and Preprocessing of real data in one step, which opens the
    # Processing layout; here: the folder of the recordings, the one recording selected, and the way to the layout
    proc = ('<section data-tour="proc" style="order: {{ oProc }}; display: {{ dProc }}; flex-direction: column; gap: 16px">'
            '<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 16px"><h1 style="margin: 0; font-size: 26px; font-weight: 600; letter-spacing: -0.01em">'
            'Processing</h1><span style="font-size: 13px; color: var(--muted)">the recording, its regions and its preprocessing, in one layout</span></div>'
            # D-242 (V16.3): the recordings are a LIST of labelled sources; one line states the rule
            + srclist("srcRecs", "Recordings", "srec", exid="data_folder_recordings")
            + '<p data-tour="same-recs" style="margin: -6px 0 0; font-size: 13px">{{ sameLine }}</p>'
            '<div data-tour="proc-recs" data-param="selected_recording" style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px"><span style="font-size: 13px; color: var(--muted)">'
            'One at a time:</span><sc-for list="{{ recs }}" as="rc" hint-placeholder-count="3">'
            '<button type="button" onClick="{{ rc.pick }}" aria-pressed="{{ rc.pressed }}" class="ib" style="min-height: 44px; padding: 0 14px; border: 1px solid var(--line); '
            'border-radius: 22px; background: transparent; color: var(--ink); cursor: pointer; font-family: ' + G.SANS + '; font-size: 13px; font-weight: {{ rc.weight }}; '
            'display: flex; align-items: center; gap: 8px"><span aria-hidden="true" class="dot" style="width: 8px; height: 8px; border-radius: 50%; border: 1.5px solid var(--accent); '
            'background: {{ rc.mark }}"></span>{{ rc.label }}</button></sc-for>' + ibtn("exRec", "Explain: selected recording", "selected_recording") + '</div>'
            + '<sc-if value="{{ xpOn }}" hint-placeholder-val="{{ true }}">'
            + '<sc-if value="{{ prepSetup }}" hint-placeholder-val="{{ true }}">' + G.t("Setting up a model: open {{ recNow }} in Processing. Its windows show the "
              "voltage traces, the raster and the probe; the spikes, the regions and the preprocessing are drawn on them as you set them.", 14) + '</sc-if>'
            + '<sc-if value="{{ prepLoaded }}" hint-placeholder-val="{{ false }}">' + G.t("A model is loaded: its preprocessing is the model&rsquo;s, read only. Processing shows {{ recNow }} with the model&rsquo;s settings at work.", 14) + '</sc-if></sc-if>'
            + G.t("The synthetic project has no probe, no electrodes and no spike detection: each cohort is read as a recording of pooled windows, one trace per well.",
                  13, "muted", extra="display: {{ dSyn }}")
            + '<div style="display: flex; flex-wrap: wrap; gap: 8px">' + link_button("Open Processing", "Processing.dc.html", primary=True, tour="proc-link")
            + link_button("How preprocessing works", "Preprocess.dc.html", tour="prep-link") + "</div>"
            + '<sc-if value="{{ xpOn }}" hint-placeholder-val="{{ true }}">'
            + G.t("Every setting of this step is in the Settings window of the step bar, read only; they are set in Processing.", 12, "muted") + '</sc-if></section>')
    # D-246 (U1): the Run step's progress ("Progress of the job") is ISOLATED here (markup: run_progress(); its values: the block
    # "rpv" of the JS, under "the Run step (D-206)"): it will be replaced, whole, by the kit's stepper (kit_stepper)
    def run_progress():
        return progbox_markup
    progbox_markup = ('<div data-tour="rs-progress" style="display: flex; flex-direction: column; gap: 4px; padding: 12px 0">'
                      '<p role="status" aria-live="polite" style="margin: 0; min-height: 18px; font-size: 13px; color: var(--muted)">{{ rpText }}</p>'
                      '<div ref="{{ setRunStep }}" class="kt-tokens" style="max-width: 420px"></div></div>')
    def stage_row(v, extra, btn):
        return ('<div data-tour="{{ %s.tour }}" data-param="{{ %s.id }}" style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; padding: 12px 0; border-top: 1px solid var(--line); opacity: {{ %s.o }}">'
                '<span aria-hidden="true" class="dot" style="flex: none; width: 26px; height: 26px; border-radius: 50%%; border: 1.5px solid var(--accent); background: {{ %s.mark }}; '
                'display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600">{{ %s.num }}</span>'
                '<span style="flex: 1 1 200px; min-width: 0"><span style="display: block; font-size: 15px; font-weight: 600">{{ %s.label }}</span>'
                '<span style="display: block; font-size: 13px">{{ %s.desc }}</span>'
                '<span style="display: block; font-size: 12px; color: var(--muted)">{{ %s.state }}</span>' % ((v,) * 8) + extra + '</span>'
                + ibtn(v + ".ex", "{{ %s.exAria }}" % v) + '<span>' + btn + '</span></div>')
    route = ('<section data-tour="route" style="order: {{ oRoute }}; display: {{ dRoute }}; flex-direction: column; gap: 18px">'
             '<div data-param="run_route" style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px"><h1 style="margin: 0; font-size: 26px; font-weight: 600; letter-spacing: -0.01em">'
             'Where the search and the training run</h1>' + ibtn("exRoute", "Explain: where it runs", "run_route") + '</div>'
             '<div data-tour="route-choice" style="display: flex; flex-wrap: wrap; gap: 18px"><sc-for list="{{ routes }}" as="ro" hint-placeholder-count="2">'
             '<button type="button" class="lcard" data-tour="{{ ro.tour }}" onClick="{{ ro.pick }}" aria-pressed="{{ ro.pressed }}" style="flex: 1 1 260px; min-width: 0; min-height: 110px; box-sizing: border-box; padding: 20px; '
             'border: 1.5px solid var(--muted); border-radius: 20px; background: transparent; color: var(--ink); font-family: ' + G.SANS + '; cursor: pointer; text-align: left; '
             'display: flex; flex-direction: column; gap: 6px"><span style="display: flex; align-items: center; gap: 10px"><span aria-hidden="true" class="dot" style="width: 10px; '
             'height: 10px; border-radius: 50%; border: 1.5px solid var(--accent); background: {{ ro.mark }}"></span><span style="font-size: 18px; font-weight: 600">{{ ro.label }}</span></span>'
             '<span style="font-size: 14px; line-height: 1.5; color: var(--muted)">{{ ro.desc }}</span></button></sc-for></div>'
             + G.t("On both routes the order is fixed: the smoke tests, then the dry runs, then the whole chain. Each step can run only when the one before is done.", 14)
             + '<sc-if value="{{ routeNone }}" hint-placeholder-val="{{ false }}">' + G.t("Choose a route.", 13, "muted") + '</sc-if>'
             # on this computer: started by the user, locked in order, progress at three levels
             + '<sc-if value="{{ routeLocal }}" hint-placeholder-val="{{ true }}"><div data-tour="rs-list" style="display: flex; flex-direction: column">'
             '<sc-for list="{{ rsItems }}" as="rs" hint-placeholder-count="3">'
             + stage_row("rs", "", ('<button type="button" aria-disabled="{{ rs.dis }}" onClick="{{ rs.start }}" class="ib" style="min-height: 44px; padding: 10px 20px; font-size: 14px; '
                         'font-weight: 500; font-family: ' + G.SANS + '; border-radius: 22px; cursor: {{ rs.bCur }}; color: {{ rs.bFg }}; background: {{ rs.bBg }}; '
                         'border: 1px solid {{ rs.bBd }}">{{ rs.btn }}</button>'))
             + '</sc-for></div>' + run_progress() + G.t("{{ localNote }}", 12, "muted") + '</sc-if>'
             # on a cluster: folders, environments, submission settings, the file, the three things to run there
             + '<sc-if value="{{ routeCluster }}" hint-placeholder-val="{{ true }}"><div style="display: flex; flex-wrap: wrap; gap: 24px 48px">'
             '<div data-tour="cl-folders" style="flex: 1 1 380px; min-width: 0; display: flex; flex-direction: column">' + G.label("On the cluster")
             + '<sc-for list="{{ clFolders }}" as="cf2" hint-placeholder-count="4"><div data-tour="{{ cf2.tour }}" data-param="{{ cf2.id }}" style="display: flex; align-items: center; gap: 8px; padding: 8px 0; border-top: 1px solid var(--line)">'
             '<span style="flex: 1 1 auto; min-width: 0"><span style="display: block; font-size: 14px">{{ cf2.label }}</span>'
             '<span style="display: block; font-family: ' + G.MONO + '; font-size: 12px; overflow-wrap: anywhere">{{ cf2.value }}</span>'
             '<span style="display: block; font-size: 11px; color: var(--muted)">written as {{ cf2.keys }}</span></span>' + ibtn("cf2.ex", "{{ cf2.exAria }}") + '</div></sc-for>'
             + G.t("The folders you named are mapped onto the file&rsquo;s own keys, shown under each.", 12, "muted") + '</div>'
             '<div data-tour="cl-settings" style="flex: 1 1 380px; min-width: 0; display: flex; flex-direction: column">' + G.label("Submission")
             + '<sc-for list="{{ clRows }}" as="cr2" hint-placeholder-count="10">' + stepper_row("cr2") + '</sc-for>'
             + G.t("{{ clNote }}", 12, "muted") + '</div></div>'
             '<sc-if value="{{ clBad }}" hint-placeholder-val="{{ false }}"><div data-tour="cl-problem" role="alert" style="padding: 12px 14px; border: 1.5px solid var(--flag); border-radius: 14px">'
             '<sc-for list="{{ clProbs }}" as="cp" hint-placeholder-count="1"><p style="margin: 0; font-size: 14px; color: var(--flag)">{{ cp.t }}</p></sc-for></div></sc-if>'
             '<div data-tour="cl-file" style="display: flex; flex-direction: column; gap: 8px"><div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px">'
             + G.label("The project file, the part this step writes") + '<div style="flex-grow: 1"></div><span style="opacity: {{ copyO }}">'
             + text_button("{{ copyLabel }}", "copy", tour="cl-copy", extra=' aria-disabled="{{ copyDis }}"') + '</span></div>'
             '<pre style="margin: 0; max-height: 320px; overflow: auto; padding: 12px 14px; background: var(--surface); border: 1px solid var(--line); border-radius: 12px; '
             'font-family: ' + G.MONO + '; font-size: 12px; line-height: 1.6">{{ clJson }}</pre></div>'
             '<div data-tour="cs-list" style="display: flex; flex-direction: column">' + G.label("Then, on the cluster")
             + '<sc-for list="{{ clStages }}" as="cs" hint-placeholder-count="3">'
             + stage_row("cs", '<code style="display: block; margin-top: 4px; font-family: ' + G.MONO + '; font-size: 12px; overflow-wrap: anywhere">{{ cs.cmd }}</code>',
                         text_button("{{ cs.btn }}", "cs.mark2", extra=' aria-disabled="{{ cs.dis }}"'))
             + '</sc-for></div>'
             '<div data-tour="cl-call" style="padding: 12px 14px; border: 1px dashed var(--muted); border-radius: 14px">'
             '<p style="margin: 0 0 4px; font-size: 11px; color: var(--muted)">One call, proposed (not built yet)</p>'
             '<code style="display: block; font-family: ' + G.MONO + '; font-size: 13px">python -m sbitool run &lt;project&gt;.json</code>'
             '<code style="display: block; font-family: ' + G.MONO + '; font-size: 13px">sbitool.run(&quot;&lt;project&gt;.json&quot;)   # from Python, proposed</code></div>'
             '</sc-if></section>')
    job = ('<section data-tour="job" style="order: {{ oJob }}; display: {{ dJob }}; flex-direction: column; gap: 10px; padding: 8px 0 20px; border-bottom: 1px solid var(--line)">'
           '<h1 style="margin: 0; font-size: 26px; font-weight: 600; letter-spacing: -0.01em">{{ jobTitle }}</h1>'
           '<p style="margin: 0; font-size: 15px">{{ jobText }}</p>'
           '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 14px"><sc-for list="{{ jobEx }}" as="je" hint-placeholder-count="3">'
           '<span data-param="{{ je.id }}" style="display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--muted)">{{ je.label }}'
           + ibtn("je.ex", "{{ je.aria }}") + '</span></sc-for></div>'
           + G.t("It runs by the route you choose in the Run step: this computer or the HPC.", 13, "muted")
           # the folder of the simulations is named here (D-232: no Load step)
           + '<sc-if value="{{ simFileOn }}" hint-placeholder-val="{{ false }}"><div style="display: flex; flex-direction: column; gap: 10px; margin-top: 6px">'
           + srclist("srcSims", "Simulations", "sfold", exid="data_folder_simulations")
           + '<p data-tour="same-sims" style="margin: -4px 0 0; font-size: 13px">{{ sameLine }}</p></div></sc-if></section>')
    # D-238 (V9): the windows of the Model, Inference and Posterior steps are gone from the front page (the raster with its
    # controls, the run row and its progress, the result, the windows, the expert and author panels): see the report of D-238
    topbar = ('<div aria-hidden="true" style="height: 2px; opacity: {{ topO }}; transition: opacity .5s ease">'
              '<div style="height: 100%; width: {{ progW }}%; background: var(--accent); transition: width .2s linear"></div></div>')
    def cpart(label, hole):
        return ('<p style="margin: 0; font-size: 11px; color: var(--muted)">' + label + '</p>'
                '<p style="margin: 0 0 10px; font-size: 14px; line-height: 1.5">{{ cf.' + hole + ' }}</p>')
    sheet = ('<div class="scrim" onClick="{{ closeCfg }}" aria-hidden="true" style="position: absolute; inset: 0; z-index: 6; opacity: {{ cfgO }}; '
             'pointer-events: {{ cfgPE }}; background: color-mix(in srgb, var(--ground) 55%, transparent); backdrop-filter: blur(7px); '
             '-webkit-backdrop-filter: blur(7px)"></div>'
             '<section class="sheet" data-tour="cfg-sheet" role="dialog" aria-label="Settings of this step" aria-hidden="{{ cfgHidden }}" style="position: absolute; top: 0; left: 0; right: 0; '
             'margin: 0 auto; width: 720px; max-width: 94%; max-height: 92%; overflow-y: auto; z-index: 7; box-sizing: border-box; padding: 26px 30px 22px; '
             'transform: translateY({{ cfgY }}); opacity: {{ cfgO }}; pointer-events: {{ cfgPE }}; '
             'background: color-mix(in srgb, var(--ground) 88%, transparent); backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px); '
             'border: 1px solid var(--line); border-top: none; border-radius: 0 0 22px 22px">'
             '<div style="display: flex; align-items: center; gap: 12px; margin-bottom: 6px">'
             '<h2 style="margin: 0; font-size: 20px; font-weight: 600; letter-spacing: -0.01em">{{ cfgTitle }}</h2><div style="flex-grow: 1"></div>'
             + icon_button("M5 5l10 10M15 5L5 15", "Close the settings", "closeCfg", tour="cfg-close") + '</div>'
             '<sc-for list="{{ cfgItems }}" as="cf" hint-placeholder-count="3">'
             '<div class="crow" style="opacity: {{ cf.o }}; transform: translateY({{ cf.y }}); transition-delay: {{ cf.delay }}; padding: 14px 0; '
             'border-top: 1px solid var(--line)">'
             '<div data-param="{{ cf.id }}" style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 20px">'
             '<div style="flex: 1 1 200px; min-width: 0"><p style="margin: 0; font-size: 15px; font-weight: 600">{{ cf.name }}</p>'
             '<p style="margin: 0; font-size: 12px; color: var(--muted)">{{ cf.state }}</p></div>'
             '<p style="margin: 0; flex: 0 1 auto; font-family: ' + G.MONO + '; font-size: 14px">{{ cf.value }}</p>' + ibtn("cf.ex", "{{ cf.exAria }}") +
             '<button type="button" onClick="{{ cf.toggle }}" aria-expanded="{{ cf.exp }}" class="ib" style="min-height: 44px; min-width: 124px; padding: 8px 16px; '
             'font-size: 13px; font-family: ' + G.SANS + '; color: var(--accent); background: transparent; border: 1px solid var(--line); border-radius: 22px; '
             'cursor: pointer">{{ cf.more }}</button></div>'
             '<div class="cinfo" style="max-height: {{ cf.h }}; opacity: {{ cf.io }}; overflow: hidden"><div style="padding: 14px 0 0">'
             + cpart("What it does", "what") + cpart("Works together with", "withs") + cpart("What it changes", "affects")
             + '</div></div></div></sc-for></section>')
    # the state mark of a step (D-232, V3.1): a small badge on the node, its shape telling the state (never colour alone)
    # the state mark of a step (D-242, GD9): a disc in the state's colour, ringed by the ground; the state's name is in the
    # step's name and title
    def badge(v, size, top, right, ring):
        return ('<span aria-hidden="true" data-badge="{{ %s.bBg }}" style="position: absolute; top: %s; right: %s; box-sizing: border-box; width: %s; height: %s; border-radius: 50%%; '
                'background: {{ %s.bBg }}; box-shadow: 0 0 0 %s var(--ground)"></span>' % (v, top, right, size, size, v, ring))
    # the marks' information button (D-240, V11.2): under the flow, or to the right of the last of two rows
    si_btn = ('<button type="button" id="states-info" ref="{{ setSiBtn }}" onClick="{{ toggleSi }}" aria-haspopup="dialog" aria-expanded="{{ siExpanded }}" '
              'aria-controls="states-info-panel" aria-label="What the steps\u2019 marks mean" title="What the steps\u2019 marks mean" class="ib" style="flex: none; '
              'width: {{ geo.infoH }}px; height: {{ geo.infoH }}px; padding: 0; border: 1px solid var(--line); border-radius: 50%; background: var(--ground); color: var(--accent); '
              'cursor: pointer; font-family: Georgia, serif; font-style: italic; font-size: 15px; font-weight: 600">i</button>')
    flowbar = ('<nav aria-label="Steps from the recording to the posterior" data-tour="flow" class="flowbar" style="position: relative; box-sizing: border-box; min-height: {{ flowMinH }}; '
               'display: flex; flex-wrap: wrap; align-items: center; align-content: center; '
               'justify-content: center; gap: 8px 16px; padding: {{ flowPad }}; border-bottom: {{ flowBorder }}">'
               '<div style="display: {{ stepUi }}; align-items: center">' + icon_button("M4 5h5v5H4zM11 10h5v5h-5zM9 7.5h4.5V10", "Show the whole flow", "home", tour="flow-home") + '</div>'
               # D-247 (V16.7): the waves behind the flow of steps, and only there (not in a step's row of dots)
               '<div data-role="flow-steps" style="position: relative; z-index: 1; display: flex; flex-wrap: wrap; align-items: {{ flowAlign }}; justify-content: center; gap: {{ flowGap }}">'
               '<sc-for list="{{ flow }}" as="fl" hint-placeholder-count="7">'
               # the full pipeline in two rows of three (D-240, V11.1): a blank before the first step and after the last, a stub
               # at the end of the first row and at the start of the second, and the break between them (its height is the rows' gap)
               '<span aria-hidden="true" data-role="row-blank" style="display: {{ fl.lead }}; flex: none; width: {{ fl.connW }}; height: 1px"></span>'
               '<span aria-hidden="true" data-role="row-blank" style="display: {{ fl.brkD }}; flex: none; width: {{ fl.connW }}; height: 1px"></span>'
               '<span aria-hidden="true" data-role="row-break" style="display: {{ fl.brkD }}; flex: 0 0 100%; height: {{ geo.rowGap }}px"></span>'
               '<span aria-hidden="true" class="node" data-role="{{ fl.connRole }}" style="display: {{ fl.conn }}; flex: none; width: {{ fl.connW }}; height: {{ fl.connH }}; margin-top: {{ fl.connTop }}; background: {{ fl.connBg }}"></span>'
               # the step's state: its mark on the node, its word and reason in the button's name and title, and on hover and focus in the
               # line under the flowchart
               '<button type="button" data-tour="{{ fl.tour }}" data-state="{{ fl.st }}" onClick="{{ fl.pick }}" onMouseEnter="{{ fl.enter }}" onMouseLeave="{{ fl.leave }}" '
               'onFocus="{{ fl.enter }}" onBlur="{{ fl.leave }}" aria-label="{{ fl.aria }}" title="{{ fl.tip }}" style="display: flex; flex-direction: column; '
               'align-items: center; justify-content: center; gap: {{ nodeGap }}; min-width: 30px; min-height: 44px; padding: 6px 2px; background: transparent; border: none; '
               'cursor: pointer; font-family: ' + G.SANS + '; color: var(--ink)">'
               '<span style="position: relative; display: block">'
               '<span class="grow" style="position: relative; display: block; transform: scale({{ fl.sc }}); transition: transform .25s ease">'
               '<span class="node" data-role="circle" style="box-sizing: border-box; width: {{ fl.size }}; height: {{ fl.size }}; border-radius: 50%; border: {{ fl.bw }} solid var(--accent); '
               'background: {{ fl.bg }}; opacity: {{ fl.dotO }}; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 600; '
               'color: var(--accent)"><svg class="node" aria-hidden="true" ref="{{ fl.icoRef }}" data-anim="{{ fl.anim }}" data-step="{{ fl.key }}" viewBox="0 0 20 20" '
               'style="width: {{ fl.icoW }}; height: {{ fl.icoW }}; opacity: {{ fl.numO }}; display: block">'
               # the step's icon in its parts (D-242, V16.2): at rest they are exactly the still icon; on hover, focus and the page's
               # opening each part is traced or faded in, in turn
               '<sc-for list="{{ fl.parts }}" as="pp" hint-placeholder-count="5"><path data-part="{{ pp.i }}" pathLength="1" d="{{ pp.d }}" fill="none" stroke="currentColor" '
               'stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></sc-for></svg></span>'
               + '<span style="opacity: {{ fl.markO }}; transition: opacity .2s ease">' + badge("fl", "{{ fl.bSize }}", "{{ fl.bTop }}", "{{ fl.bRight }}", "{{ fl.bRing }}") + '</span></span>'
               # the substeps' dots on the GROWN circle's outline (D-236, V6.3; D-242, V16.1: each holds its substep's icon), equally
               # spaced from the top, clockwise; outside the growing box, so that the dots and their icons keep their size
               '<sc-if value="{{ fl.subOn }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ fl.subs }}" as="sd" hint-placeholder-count="4">'
               + minimark("sd", "{{ geo.dot }}px", "{{ geo.ico }}px", "position: absolute; z-index: 2; left: {{ sd.x }}; top: {{ sd.y }}; ",
                          ' data-dot="{{ sd.st }}" data-ang="{{ sd.ang }}" data-ico="{{ sd.iconOn }}"')
               + '</sc-for></sc-if>'
               # their names, listed above the circle in the dots' order (names placed radially would meet the step's own name
               # under the circle; above it there is room in every layout)
               '<sc-if value="{{ fl.subOn }}" hint-placeholder-val="{{ false }}"><span data-role="sub-list" style="position: absolute; z-index: 15; bottom: calc(100% + {{ geo.listOff }}px); left: 50%; '
               'transform: translateX(-50%); box-sizing: border-box; padding: {{ geo.listPad }}px 16px; display: grid; grid-template-columns: max-content max-content; gap: 0 20px; '
               'font-size: {{ geo.listFs }}px; text-align: left; color: var(--ink); background: var(--surface); border: 1px solid var(--line); border-radius: 14px; pointer-events: none">'
               + biglist_t.replace("{{ LIST }}", "{{ fl.subs }}") + '</span></sc-if></span>'
               '<span class="node" data-role="step-text" style="display: block; overflow: hidden; max-width: {{ fl.textW }}; max-height: {{ fl.textH }}; opacity: {{ fl.textO }}; text-align: center">'
               '<span style="display: block; width: {{ geo.textW }}px; font-size: {{ geo.nameFs }}px; line-height: {{ geo.nameLh }}px; font-weight: 600">{{ fl.label }}</span>'
               '<span style="display: block; width: {{ geo.textW }}px; font-size: {{ geo.descFs }}px; line-height: {{ geo.descLh }}px; color: var(--muted)">{{ fl.desc }}</span></span>'
               '</button><span data-role="row-blank" style="position: relative; display: {{ fl.tail }}; flex: none; width: {{ fl.connW }}; height: 1px">'
               # the two rows: the marks' button to the right of the last row, level with its circles (outside the rows' width, so the
               # columns stay aligned)
               '<sc-if value="{{ fl.siHere }}" hint-placeholder-val="{{ false }}"><span style="position: absolute; z-index: {{ siZ }}; left: 0; '
               'top: calc({{ fl.connTop }} - {{ geo.infoH }}px / 2); display: block">' + si_btn + '</span></sc-if></span></sc-for></div>'
               '<div data-tour="step-nav" style="display: {{ stepUi }}; flex-wrap: wrap; align-items: center; gap: 4px 12px">'
               '<span style="min-width: 170px; font-size: 14px; font-weight: 600">{{ stageTitle }}</span>'
               + '<div data-tour="step-settings" style="display: {{ dCfgBtn }}">' + text_button("Settings", "openCfg") + '</div>'
               + text_button("Back", "prev") + text_button("Next", "next", primary=True, tour="step-next") + '</div>'
               # the line under the flowchart (the whole flow): on hover or focus, the step's state and its reason; in the same place, at
               # rest and with Explanations on, the one information button of the marks (D-240, V11.2: the legend line is gone). The
               # button is only made transparent while a step is pointed at, so that it keeps its place in the keyboard's order
               '<div data-tour="flow-states" role="status" aria-live="polite" style="flex: 1 1 100%; display: flex; justify-content: center">'
               '<div style="position: relative; width: 100%; min-height: {{ stateH }}; display: flex; justify-content: center; align-items: center">'
               '<sc-if value="{{ hovBig }}" hint-placeholder-val="{{ false }}"><p style="position: absolute; z-index: 1; left: 0; right: 0; top: 50%; transform: translateY(-50%); '
               'margin: 0; min-height: 24px; font-size: 13px; line-height: 24px; text-align: center; pointer-events: none">'
               '<span style="font-weight: 600">{{ hovStep }}</span> &middot; {{ hovWord }} &middot; <span style="color: var(--muted)">{{ hovReason }}</span></p></sc-if>'
               '<sc-if value="{{ siLine }}" hint-placeholder-val="{{ true }}"><div style="position: relative; z-index: {{ siZ }}; display: flex; justify-content: center; '
               'opacity: {{ siBtnO }}; transition: opacity .2s ease">'
               + si_btn + '</div></sc-if>'
               '<sc-if value="{{ siOpen }}" hint-placeholder-val="{{ false }}"><div id="states-info-panel" ref="{{ setSiPanel }}" role="dialog" aria-label="The steps\u2019 marks" '
               'style="position: absolute; z-index: 19; top: {{ siTop }}; left: 50%; transform: translateX(-50%); width: max-content; max-width: calc(100vw - 48px); box-sizing: border-box; '
               'padding: {{ geo.siPad }}px 16px; display: grid; grid-template-columns: max-content max-content; gap: 0 28px; text-align: left; background: var(--surface); '
               'border: 1px solid var(--line); border-radius: 14px; box-shadow: 0 12px 40px color-mix(in srgb, var(--ink) 14%, transparent)">'
               '<sc-for list="{{ stLegend }}" as="sl" hint-placeholder-count="4"><div data-mark="{{ sl.code }}" style="display: flex; align-items: center; gap: 8px; '
               'height: {{ geo.siRowH }}px; white-space: nowrap; font-size: 12px">'
               '<span style="position: relative; flex: none; display: block; width: 16px; height: 16px">' + badge("sl", "16px", "0", "0", "1.5px") + '</span>'
               '<span style="font-size: 13px; font-weight: 600">{{ sl.word }}</span><span style="color: var(--muted)">{{ sl.line }}</span></div></sc-for></div></sc-if></div>'
               '<sc-if value="{{ hovCompact }}" hint-placeholder-val="{{ false }}"><p role="tooltip" style="position: absolute; z-index: 12; top: 100%; left: 50%; transform: translateX(-50%); '
               'margin: 6px 0 0; padding: 8px 14px; max-width: min(720px, 92%); box-sizing: border-box; font-size: 13px; line-height: 1.45; text-align: center; '
               'background: var(--surface); border: 1px solid var(--line); border-radius: 14px; box-shadow: 0 8px 24px color-mix(in srgb, var(--ink) 12%, transparent)">'
               '<span style="font-weight: 600">{{ hovStep }}</span> &middot; {{ hovWord }} &middot; <span style="color: var(--muted)">{{ hovReason }}</span>'
               # in the row of dots the circles are too small for the substeps' dots: they are listed in the bubble
               '<span style="display: flex; flex-wrap: wrap; justify-content: center; gap: 2px 14px; margin-top: 4px; font-size: 12px">' + sublist("hovSubs") + '</span></p></sc-if>'
               '</div></nav>')
    # the Summary step's window (D-242, V16.4): which batches, how they are shown, which contents; under "Save" the export
    # sets, each showing the tree it will write before anything is saved. The old illustrative table is gone
    def glabel(text, key="", icon_key=None):
        return ('<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; min-height: 24px">' + (sicon(icon_key, 16) if icon_key else "")
                + '<span style="font-size: 13px; font-weight: 600">' + text + '</span>' + (keytag(key) if key else "") + '</div>')
    summary = ('<section data-tour="summary" style="order: {{ oSummary }}; display: {{ dSummary }}; flex-direction: column; gap: 18px">'
               '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px">'
               '<h1 style="margin: 0; font-size: 26px; font-weight: 600; letter-spacing: -0.01em">Summary</h1>' + infop("infoSum") + '</div>' + infotext("infoSum")
               + '<div data-display="Summary: batches, how shown, contents" style="display: flex; flex-wrap: wrap; gap: 14px 40px">'
               '<div data-tour="sum-batches" style="flex: 1 1 320px; min-width: 0; display: flex; flex-direction: column; gap: 6px">' + glabel("Batches", "summary.batches")
               + chips("sumBatches", "sb2", "Batches") + '</div>'
               '<div data-tour="sum-show" style="flex: 0 1 auto; min-width: 0; display: flex; flex-direction: column; gap: 6px">' + glabel("Shown", "summary.show")
               + seg("sumShow", "sw2", "Shown") + '</div>'
               '<div data-tour="sum-contents" style="flex: 1 1 100%; min-width: 0; display: flex; flex-direction: column; gap: 6px">' + glabel("Contents", "summary.contents", "sres")
               + '<div role="group" aria-label="Contents" style="display: flex; flex-wrap: wrap; gap: 4px"><sc-for list="{{ sumRows }}" as="sr" hint-placeholder-count="5">'
               '<button type="button" role="checkbox" data-tour="{{ sr.tour }}" aria-checked="{{ sr.checked }}" aria-disabled="{{ sr.dis }}" title="{{ sr.tip }}" onClick="{{ sr.toggle }}" '
               'style="min-height: 32px; padding: 0 12px; border: 1px solid var(--line); border-radius: 16px; background: {{ sr.fill }}; color: {{ sr.fg }}; opacity: {{ sr.o }}; cursor: pointer; '
               'font-family: ' + G.SANS + '; font-size: 12px">{{ sr.label }}</button></sc-for></div></div></div>'
               # Save: the export sets
               '<div data-tour="save" style="display: flex; flex-direction: column; gap: 10px; padding-top: 14px; border-top: 1px solid var(--line)">'
               '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px">' + sicon("sexp", 20)
               + '<h2 style="margin: 0; font-size: 18px; font-weight: 600">Save</h2><span style="font-size: 12px; color: var(--muted)">{{ setCount }}</span>' + keytag("export.sets[]")
               + infop("infoExp") + '<div style="flex-grow: 1"></div>'
               '<button type="button" data-role="set-add" onClick="{{ addSet }}" class="ib" style="display: flex; align-items: center; gap: 6px; min-height: 36px; padding: 0 14px 0 10px; '
               'border: 1px solid var(--line); border-radius: 18px; background: transparent; color: var(--ink); cursor: pointer; font-family: ' + G.SANS + '; font-size: 13px">'
               + sicon("add", 15) + 'Add an export set</button></div>' + infotext("infoExp")
               + '<div role="tablist" aria-label="Export sets" data-role="set-tabs" style="display: flex; flex-wrap: wrap; gap: 6px"><sc-for list="{{ setTabs }}" as="st2" hint-placeholder-count="1">'
               '<button type="button" role="tab" data-tour="{{ st2.tour }}" aria-selected="{{ st2.sel }}" onClick="{{ st2.pick }}" style="min-height: 34px; padding: 0 14px; border: 1.5px solid {{ st2.bd }}; '
               'border-radius: 17px; background: {{ st2.fill }}; color: var(--ink); cursor: pointer; font-family: ' + G.MONO + '; font-size: 12px">{{ st2.label }}</button></sc-for></div>'
               '<sc-if value="{{ setNone }}" hint-placeholder-val="{{ false }}"><p style="margin: 0; font-size: 13px; color: var(--muted)">No export set yet.</p></sc-if>'
               '<sc-if value="{{ setOn }}" hint-placeholder-val="{{ true }}"><div data-tour="set-editor" data-display="An export set: its batches, contents, formats and destination" '
               'style="display: flex; flex-wrap: wrap; gap: 16px 32px">'
               '<div style="flex: 1 1 400px; min-width: 0; display: flex; flex-direction: column; gap: 10px">'
               '<div style="display: flex; flex-direction: column; gap: 4px">' + glabel("Name", "export.sets[].name")
               + '<input type="text" data-role="set-name" value="{{ setEd.name }}" onChange="{{ setEd.nameIn }}" aria-label="Name of the export set" spellcheck="false" autocomplete="off" '
               'style="box-sizing: border-box; width: 260px; max-width: 100%; min-height: 36px; padding: 6px 10px; border: 1px solid var(--line); border-radius: 10px; background: var(--ground); '
               'color: var(--ink); font-family: ' + G.MONO + '; font-size: 13px"/>'
               '<sc-if value="{{ setEd.nameErrOn }}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin: 0; font-size: 12px; color: var(--flag)">{{ setEd.nameErr }}</p></sc-if></div>'
               '<div style="display: flex; flex-direction: column; gap: 4px">' + glabel("Batches", "export.sets[].batches") + chips("setEd.batches", "eb2", "Batches of the set") + '</div>'
               '<div style="display: flex; flex-direction: column; gap: 4px">' + glabel("Contents", "export.sets[].contents") + chips("setEd.contents", "ec2", "Contents of the set") + '</div>'
               '<div style="display: flex; flex-direction: column; gap: 4px"><sc-for list="{{ setEd.formats }}" as="fm" hint-placeholder-count="3">'
               '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px"><span style="flex: 0 0 64px; font-size: 13px; font-weight: 600">{{ fm.label }}</span>'
               + seg("fm.opts", "fo", "Format") + '<span data-key="{{ fm.key }}" style="font-size: 11px; color: var(--muted)"><code style="font-family: ' + G.MONO + '">{{ fm.key }}</code> &middot; proposed</span></div></sc-for></div>'
               '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px">'
               '<button type="button" role="checkbox" data-role="set-cfg" aria-checked="{{ setEd.withCfg }}" onClick="{{ setEd.toggleCfg }}" style="min-height: 32px; padding: 0 12px; border: 1px solid var(--line); '
               'border-radius: 16px; background: {{ setEd.cfgFill }}; color: {{ setEd.cfgFg }}; cursor: pointer; font-family: ' + G.SANS + '; font-size: 12px">With the configuration</button>'
               '<button type="button" role="checkbox" data-role="set-pf" aria-checked="{{ setEd.withPf }}" onClick="{{ setEd.togglePf }}" style="min-height: 32px; padding: 0 12px; border: 1px solid var(--line); '
               'border-radius: 16px; background: {{ setEd.pfFill }}; color: {{ setEd.pfFg }}; cursor: pointer; font-family: ' + G.SANS + '; font-size: 12px">With the project file</button>'
               + keytag("export.sets[].with_config") + keytag("export.sets[].with_project_file") + '</div>'
               '<div data-tour="set-dest" style="display: flex; flex-direction: column; gap: 4px">' + glabel("Destination", "export.sets[].destination")
               + '<div role="radiogroup" aria-label="Destination" style="display: flex; flex-direction: column; gap: 4px">'
               '<button type="button" role="radio" aria-checked="{{ setEd.destInC }}" onClick="{{ setEd.pickIn }}" style="display: flex; align-items: center; gap: 8px; min-height: 32px; padding: 0 8px; '
               'border: none; border-radius: 10px; background: transparent; color: var(--ink); cursor: pointer; text-align: left; font-family: ' + G.SANS + '; font-size: 12px">'
               '<span aria-hidden="true" style="flex: none; width: 10px; height: 10px; border-radius: 50%; border: 1.5px solid var(--accent); background: {{ setEd.destInFill }}"></span>'
               '<code style="font-family: ' + G.MONO + '; overflow-wrap: anywhere">{{ setEd.destDefault }}</code></button>'
               '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px">'
               '<button type="button" role="radio" data-role="set-out" aria-checked="{{ setEd.destOutC }}" onClick="{{ setEd.pickOut }}" style="display: flex; align-items: center; gap: 8px; min-height: 32px; padding: 0 8px; '
               'border: none; border-radius: 10px; background: transparent; color: var(--ink); cursor: pointer; font-family: ' + G.SANS + '; font-size: 12px">'
               '<span aria-hidden="true" style="flex: none; width: 10px; height: 10px; border-radius: 50%; border: 1.5px solid var(--accent); background: {{ setEd.destOutFill }}"></span>Elsewhere</button>'
               '<sc-if value="{{ setEd.destOut }}" hint-placeholder-val="{{ false }}"><input type="text" value="{{ setEd.destPath }}" onChange="{{ setEd.destPathIn }}" aria-label="Destination of the set" '
               'spellcheck="false" autocomplete="off" style="flex: 1 1 220px; min-width: 0; box-sizing: border-box; min-height: 32px; padding: 4px 10px; border: 1px solid var(--line); border-radius: 10px; '
               'background: var(--ground); color: var(--ink); font-family: ' + G.MONO + '; font-size: 12px"/></sc-if></div>'
               '<sc-if value="{{ setEd.destOut }}" hint-placeholder-val="{{ false }}"><p data-role="set-outside" role="note" style="margin: 0; font-size: 12px; color: var(--flag)">'
               'Writes outside the project&rsquo;s folder.</p></sc-if></div></div></div>'
               # what it will write
               '<div data-tour="set-tree" style="flex: 1 1 360px; min-width: 0; display: flex; flex-direction: column; gap: 6px">'
               '<span style="font-size: 13px; font-weight: 600">Will write</span>'
               '<div role="tree" aria-label="What the set will write" style="padding: 8px 10px; border: 1px solid var(--line); border-radius: 12px; background: var(--surface); max-height: 300px; overflow: auto">'
               '<sc-for list="{{ setEd.tree }}" as="tr2" hint-placeholder-count="6"><p role="treeitem" style="margin: 0; padding-left: {{ tr2.pad }}; font-family: ' + G.MONO + '; font-size: 12px; '
               'line-height: 1.75; font-weight: {{ tr2.w }}; white-space: nowrap">{{ tr2.t }}</p></sc-for></div>'
               '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px">' + text_button("{{ setEd.saveLabel }}", "setEd.save", primary=True, extra=' data-role="set-save"')
               + text_button("Remove the set", "setEd.remove", extra=' data-role="set-remove"') + '</div></div></div></sc-if></div>'
               + "</section>")
    # the first page: the logo alone on the palette's ground (D-197, H); nothing of the interface is rendered with it.
    # D-249 (V18.10): the present opening -- this markup and the component's _setLogoFn / _enter -- is ONE piece, replaced
    # whole by the sequence of V18 (loading on the sharp waves, the logo absorbed, the page racking to blur)
    def opening():
        return splash
    splash = ('<sc-if value="{{ splashOn }}" hint-placeholder-val="{{ true }}"><div data-role="opening" style="position: fixed; inset: 0; z-index: 50; box-sizing: border-box; '
              'padding: 40px 24px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18px; pointer-events: none">'
              + logo_canvas(520, "setLogo")
              + '<div ref="{{ setWord }}" style="font-size: 40px; font-weight: 600; letter-spacing: -0.02em">sbitool</div>'
              '<div style="position: absolute; top: 20px; right: 24px; display: flex; gap: 8px; pointer-events: auto; visibility: {{ skipVis }}">'
              '<button type="button" onClick="{{ skip }}" class="ib" style="min-height: 44px; padding: 0 18px; border: 1px solid var(--line); border-radius: 22px; '
              'background: var(--ground); color: var(--muted); font-family: ' + G.SANS + '; font-size: 13px; cursor: pointer">Skip</button></div></div></sc-if>')
    # D-249 (V18): ONE root and ONE background canvas from the first frame of the opening to the page in use; the page is
    # mounted from its fade's start and fades in under the opening's overlay, which goes when the page is in use
    body = ('<div class="viewer {{ palClass }}' + (' kt-tokens' if KIT_LOOK else '') + '" ref="{{ setRoot }}"' + (' data-kit="{{ kitCommit }}"' if KIT_LOOK else '') + ' style="position: relative; overflow: clip; font-family: %s; background: var(--ground); color: var(--ink); min-height: 100vh">'
            '<canvas id="page-bg" ref="{{ setPageBg }}" aria-hidden="true" style="position: fixed; left: 0; top: 0; width: 100vw; height: 100vh; z-index: 0; '
            'pointer-events: none; display: block"></canvas>'
            '<sc-if value="{{ appOn }}" hint-placeholder-val="{{ true }}"><div data-role="page" style="position: relative; z-index: 1; opacity: {{ pageO }}; pointer-events: {{ pagePE }}; '
            'transition: opacity .12s linear">'
            '%s%s%s<sc-if value="{{ projOn }}" hint-placeholder-val="{{ true }}"><main style="padding: {{ mainPad }}; max-width: 1240px; margin: 0 auto; box-sizing: border-box; display: flex; flex-direction: column; gap: 28px">'
            '%s<div style="order: {{ oRow }}; display: flex; flex-wrap: wrap; gap: 36px 56px">%s%s</div>%s%s%s%s%s%s%s%s</main></sc-if></div></sc-if>'
            % (G.SANS, header, menu + wfmenu + pjmenu + tours + inspector + pfpanel + sheet + layoutwin + newdlg + opendlg + ring + coach,
               '<sc-if value="{{ projOn }}" hint-placeholder-val="{{ true }}">' + flowbar + topbar + '</sc-if>' + noproj, "", "", "", proc, results, "", "", "", "", "",
               summary + job + arch + route)
            + opening() + '</div>')
    props = json.dumps({"palette": {"editor": "enum", "options": list(G.ORDER), "default": pal},
                        "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
                        "$preview": {"width": 1360, "height": 1360}})
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Guided layer, interactive, palette %s</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700&family=Lora:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<style>
%s
</style>
</helmet>
%s
</x-dc>
<script type="text/x-dc" data-dc-script data-props='%s'>%s</script>
</body>
</html>
""" % (G.PALETTES[pal]["label"], extra_css, kit_controls(body.replace("%%", "%")), props, js)


PAGE_DETAIL = {
    "start": "The data source is a state of the viewer (`src`): with the synthetic tutorial data every value the synthetic project fixes is the "
             "project's own, read from its configuration (synth.json), its recorded-path evaluation (synth_rec_eval.json) and the bench generator's "
             "axis table when the frame is generated. The simulated arm draws theta uniformly on (0, 1)^10 with two wells per theta; each cohort has "
             "3 conditions x 9 donors x 2 wells x 6 windows, one theta per donor drawn from its condition's distribution, recorded with the bank but withheld from training; "
             "R3 adds a range shift of the free axes, a drift and a contamination at gap severity pi = 0.3. The states of the steps are an example project's "
             "(illustrative): Processing is done when the list of the recordings' sources holds one, Simulation when the simulations' list does, Run when its "
             "three steps are done; Results is blocked by Run until then, and Summary by Results.",
    "proc": "The Processing step replaces the Recording, Regions and Preprocessing steps: the recording, its electrodes and regions, and its "
            "preprocessing are set in one layout, Processing, where the data are always shown and the results of the preprocessing and of "
            "the analysis are drawn on them. The step's settings window lists the spike detection (method, peak sign, threshold, peak isolation window), "
            "the regions (excluded electrodes, rate threshold, electrodes per region) and the preprocessing (bin width, smoothing width, window length), "
            "read only. The synthetic project's windows are x[s] = R~[s] / N: the population count per bin of 1 / f_s (f_s = 100 Hz), smoothed by a "
            "Gaussian of sd 40 ms and divided by N = 100 neurons; a window is 180 s, 18,000 bins.",
    "projects": "A project is a name and a folder, <path>/<name>/ (proposed keys project.name and project.folder). Every file the tool generates on "
                "this computer is written in that folder: project.json, config/, processed/<label>/, analysis/<label>/, results/, exports/, jobs/ and "
                "logs/ (folder names proposed); the recordings, the simulations and the model are read where they are. New project refuses an empty name, "
                "a name that is not a valid folder name and a folder that exists with something in it; Create needs the name and the path only. Open a "
                "project refuses a folder without a project.json and offers to start a new project from a project file. The folders the dialogs list "
                "are illustrative: in the application the tool's server lists them.",
    "summary": "The Summary chooses the batches (summary.batches), how they are shown -- pooled, side by side, or both (summary.show) -- and the "
               "contents (summary.contents). Each export set (export.sets[]) has a name, batches, contents, a format per kind of file (figures PNG, "
               "SVG or PDF; tables CSV or Parquet; arrays NPZ or HDF5), the configuration and the project file or not, and a destination: "
               "exports/<set name>/ in the project's folder, or a path given by the user, the one case in which the tool writes outside the project's "
               "folder. Every key here is proposed: the pipeline reads none of them yet.",
    "jobs": "Arm S has 20,000 parameter vectors, two realisations each (the wells), one window per well: 40,000 windows. The search and the "
            "training that learn from them are the architecture step's (the GP's search and the Training information): there is no step of "
            "their own.",
    "results": "The Results step replaces the Model, Inference and Posterior steps. Its three substeps each open a layout of their own: the "
               "network diagnostics (Diagnostics.dc.html), which need only the networks; the posteriors (Posteriors.dc.html) and the embeddings "
               "(Embeddings.dc.html), which also need a recording processed into its smoothed trace by the Processing step. The networks are "
               "there once the Run step's whole chain has trained them, or once a model file is chosen in this step. The inference's own "
               "settings (the span, the draws, the run) are the Posteriors layout's.",
    "arch": "The joint model is q_omega(theta | h_psi(x)): a 1-D residual convolutional encoder h_psi and a neural spline flow q_omega trained "
            "together. The layout is read only in every layer and workflow. Where the architecture is searched and trained, its left column shows the "
            "search's ranges, computed by the model builder's own space (default_joint_space for the shape p = d_theta = 10 and the E anchor 64, then "
            "the synthetic project's overrides: depth 3 to 5, embedding 16 to 64, both poolings); the expert and author layers add the loss terms' "
            "ranges (searched only by the arm that has the term). Under the drawing, \"The GP's search\" gives the budget (20 initial trials, then 4 rounds "
            "of 10; from the expert layer also the trials at once, the time limit, the seeds, the noise and the tuner's anchors) and \"Training\" the "
            "computed numbers: 60 trials per search, 5 searches, 300 trials in all, 5 members, 25 final trainings; epochs 20 per trial and 40 per member, "
            "patience 10, the batch size searched among 256, 512 and 1024. Each row names its configuration key; the steps per epoch are not shown, "
            "because the configuration has no key for the number of training rows. "
            "Where a model is loaded, it shows that model's values. Explanations, in the settings menu, hides the three texts of the selected part and "
            "keeps the drawing, its numbers and the part's title.",
    "settings": "The settings menu is common to every layout: Layer, Explanations, Motion and Palette, in this order. The layer sets which panels "
                "each step shows, how much each explanation says and which text of each tutorial step is shown. The workflows, chosen on the page, "
                "have 3, 6, 3 and 1 steps; they are chosen in the workflows' menu of the top bar, with the layouts the page leads to. The data source switches every value the synthetic project fixes.",
    "runlocal": "The order is fixed on both routes: smoke tests, dry runs, the whole chain. A dry run (today pipeline.py run --dry-run) prints the "
                "plan and the refusals -- the stage table, every job and command line it would submit, the cores -- and submits or trains nothing. With "
                "the synthetic project the whole chain is its graph: the simulated bank (20 shards), the two cohorts' banks, five searches of 60 trials "
                "and five best fits of 5 members. Running it on this computer through the tool is proposed: today the sequencer submits to a PBS "
                "cluster only, and the prototype simulates the progress.",
    "runcluster": "The block uses the pipeline's configuration keys (config.py SCHEMA): paths.*, envs.*, search.trial.*, "
                  "search.max_concurrent_trials, search.max_total_walltime_h, best_fit.*, driver.*, resources.max_cores, and for the synthetic kind "
                  "synthetic.bank_job.ncpus. The rule is the one config.validate applies: resources.max_cores must be at least driver.ncpus plus the "
                  "largest of search.trial.ncpus, best_fit.ncpus and the bank job's cores (for recordings: sim.ncpus and bank.verify.ncpus as well); "
                  "with a list of searches, each search's own cap must hold its largest job and fit in max_cores less driver.ncpus. Today the three "
                  "stages are the smoke tests (separate files), pipeline.py run --dry-run and pipeline.py submit; the single call "
                  "python -m sbitool run <project>.json is proposed.",
    "layouts": "A layout is kept per step of the workflow; an element added by a click goes last; dragging a card onto another places it before "
               "it. Changing the layer resets every layout to the preset of that layer.",
}


def write_page():
    """tours/main.md from the tours: each step at the standard level, one 'In more detail' paragraph per tour (expert)."""
    T = json.loads(_read(TOURS_PATH))

    def nm(x):
        import re
        x = x.replace("@synth@", NAMES["presets"]["synth"])
        return re.sub(r"@(A1|A2|A5)@", lambda m: NAMES["arms"][m.group(1)], x)
    out = ["# The viewer: tutorial", "",
           "The viewer is the front page of the application: from it every step of an analysis is reached, with its state, and every layout is opened. "
           "This page follows the same tours as the interactive tutorials (the Tutorials button at the top of the viewer), step for step, so it can "
           "be read without them.", "",
           "## The data the tutorials run on", "",
           nm(T["data"]), "",
           "The synthetic project is a test with known answers. Its windows are simulated by the bench burst generator, so the true parameters "
           "behind every window are known: the simulated arm draws " + "{:,}".format(SYNTH["sim_theta"]) + " parameter vectors uniformly on the box "
           "of the " + str(SYNTH["p"]) + " parameters, two wells each, one window of " + ("%g" % SYNTH["T_win"]) + " s per well ("
           + "{:,}".format(SYNTH["sim_windows"]) + " windows). Each cohort stands in for a recording: " + str(SYNTH["conditions"]) + " conditions x "
           + str(SYNTH["cohorts"][0]["donors"] // SYNTH["conditions"]) + " donors x " + str(SYNTH["wells_per_donor"]) + " wells x "
           + str(SYNTH["cohorts"][0]["per_well"]) + " windows = " + str(SYNTH["cohorts"][0]["windows"]) + " windows; its parameters are recorded "
           "with it and withheld from training, which is how the project's evaluation checks the posteriors. Cohort R3 was built with a "
           "deliberate gap from the simulator. A window flagged by the gate is one whose embedding looks unlike those of simulated windows "
           "(p below " + ("%g" % SYNTH["alpha"]) + ").", "",
           "The synthetic project has no probe, no electrodes and no spike detection: the raster shown with it is the "
           "viewer's own illustrative signal, and so are the posterior values and the counts of flagged windows. The screens say so where it applies.", "",
           "To follow a tour by hand, open the project menu at the top left and choose the synthetic tutorial data under Data. In the steps below, \"Do it for "
           "me\" in the interactive tour performs the step for you.", ""]
    for k, tour in enumerate(T["tours"]):
        out += ["## Tour %d: %s" % (k + 1, nm(tour["title"])), "", nm(tour["about"]) + " About %d minutes." % tour["minutes"], ""]
        for i, st in enumerate(tour["steps"]):
            std, gd = nm(st["text"]["standard"]), nm(st["text"]["guided"])
            if not (st.get("action") or "").startswith("setup_") and gd != std:
                std = gd + " " + std
            line = "%d. **%s.** %s" % (i + 1, nm(st["title"]), std)
            out.append(line)
        out += ["", "In more detail: " + PAGE_DETAIL[tour["id"]], ""]
    text = "\n".join(out)
    text.encode("ascii")
    for path in (PAGE_PATH, os.path.join(ROOT, "main.md")):
        with io.open(path, "w", encoding="ascii", newline="\n") as fh:
            fh.write(text)
    print("main.md", len(text))


if __name__ == "__main__":
    ROOT = next((a for a in sys.argv[1:] if not a.endswith(".json")), ROOT)
    os.makedirs(ROOT, exist_ok=True)
    write_page()
    names = {"forest": "Main.dc.html", "teal": "Guided-Teal.dc.html", "rose": "Guided-Rose.dc.html", "olive": "Guided-Olive.dc.html"}
    text = logo_board("rose")
    with io.open(os.path.join(ROOT, "Logo.dc.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("Logo.dc.html", len(text))
    for pal, name in names.items():
        text = interactive(pal)
        text.encode("utf-8")
        with io.open(os.path.join(ROOT, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(name, len(text))
    # D-282: the opening's way is fixed (source); Opening-Concealed / Opening-Source are no longer written
    KIT_LOOK = True
    _kb = kit_build_mod()
    KIT_INFO_ICON, KIT_CLOSE_ICON = _kb.ICONS["INFO"], _kb.ICONS["CLOSE"]
    text = interactive("forest")
    with io.open(os.path.join(ROOT, "Main-Kit.dc.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("Main-Kit.dc.html", len(text))
    KIT_LOOK = False
