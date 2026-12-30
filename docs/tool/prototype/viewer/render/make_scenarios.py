#!/usr/bin/env python3
"""The front page's render scenarios (block V5): the flowchart, each step's window, the Model part's states, in one layer.

    python3 make_scenarios.py <Main.dc.html> <folder>

writes sc_<layer>.json (the windows at three sizes), sc_palettes.json and sc_tours.json (every tour walked, in the
check's own order: each step's action, then Next). ASCII only."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIZES = ["1440x900", "1280x800", "1100x760"]
RUN = {"wf": "full", "stage": "run", "src": "synth"}
T0 = "2026-12-30T10:00:00Z"
JOB = {"dest": "/home/you/sbi-projects/synth/jobs/synth_cluster", "written": T0, "paths": [
    "/home/you/sbi-projects/synth/jobs/synth_cluster/" + n for n in ("synth.json", "synth_rec_eval.json", "COMMANDS.txt")]}
MODEL = {"label": "A1", "name": "synth A1", "path": "/home/you/sbi-projects/synth/exports/synth_A1.sbibundle", "exported_utc": T0}
BASE = {"entered": True, "src": "demo", "wf": "full", "stage": "flow", "route": None, "pl": None, "ent": None, "recSel": 0, "xp": False, "hov": None,
        "clOpen": False, "fileOpen": False, "evOpen": False, "cl": None, "ex": None, "path": None, "comp": None, "archEx": None, "loaded": None, "srcs": None, "pipe": None, "evFile": None}
STATES = [
    ("flow_full", {}), ("flow_infer", {"wf": "infer"}), ("proc", {"wf": "infer", "stage": "proc"}), ("proc_rec2", {"wf": "infer", "stage": "proc", "recSel": 1}),
    ("proc_synth", {"src": "synth", "stage": "proc"}), ("sim", {"src": "synth", "stage": "sim"}), ("arch", {"stage": "arch"}), ("arch_block", {"stage": "arch", "path": ["enc", "block", 0]}),
    ("arch_loaded", {"wf": "diag", "stage": "arch"}), ("results", {"wf": "infer", "stage": "results"}), ("results_rec2", {"wf": "infer", "stage": "results", "recSel": 1}),
    ("results_nomodel", {"wf": "infer", "stage": "results", "loaded": {}}), ("summary", {"wf": "infer", "stage": "summary"}),
    ("run_none", {"stage": "run"}), ("run_local", dict(RUN, route="local")),
    ("run_starting", dict(RUN, route="local", pl={"f": 0.05, "on": True, "until": "evaluation", "started": T0})),
    ("run_running", dict(RUN, route="local", pl={"f": 5.4, "on": True, "until": "evaluation", "started": T0})),
    ("run_running_demo", {"stage": "run", "route": "local", "pl": {"f": 8.4, "on": True, "until": "evaluation", "started": T0}}),
    ("run_stopped", dict(RUN, route="local", pl={"f": 5.4, "on": False, "until": "evaluation", "started": T0})),
    ("run_failed", dict(RUN, route="local", pl={"f": 6.4, "on": False, "failed": "2 of 5 members ended without a result.", "started": T0})),
    ("run_done", dict(RUN, route="local", pl={"f": 14, "on": False, "until": "evaluation", "started": T0, "done_utc": T0})),
    ("run_model", dict(RUN, route="local", pl={"f": 14, "on": False, "until": "evaluation", "started": T0, "done_utc": T0, "model": MODEL})),
    ("run_cluster", dict(RUN, route="cluster")), ("run_cluster_open", dict(RUN, route="cluster", clOpen=True)), ("run_cluster_rule", dict(RUN, route="cluster", cl={"max_cores": 10})),
    ("run_job", dict(RUN, route="cluster", pl={"job": JOB})), ("run_job_model", dict(RUN, route="cluster", pl={"job": JOB, "model": MODEL})),
    ("run_eval", dict(RUN, route="local", evOpen=True)), ("run_nofile", dict(RUN, route="local", pipe=False)), ("run_noeval", dict(RUN, route="local", evFile=False))]


def ev(st):
    # None is undefined for the page where it means "the state's default"
    full = dict(BASE, **st)
    js = ",".join("%s:%s" % (k, "undefined" if v is None else json.dumps(v)) for k, v in full.items())
    return "(window.__dc.inst.setState({%s}),window.scrollTo(0,0),1)" % js


def scenario(frame, layer, states, sizes, palette="rose", full=True):
    steps = [{"name": "in", "eval": "(window.__dc.inst._enter(),1)", "wait": 1500}]
    for name, st in states:
        steps.append({"name": name, "eval": ev(dict(st, layer=layer, pal=palette)), "wait": 450, "screenshot": True, "fullPage": full, "audit": True})
    return {"frame": frame, "sizes": sizes, "props": {"layer": layer, "palette": palette}, "steps": steps}


def main(frame, out):
    tours = json.load(open(os.path.join(HERE, "..", "main.tours.json"), encoding="ascii"))["tours"]
    os.makedirs(out, exist_ok=True)
    files = {"sc_%s" % layer: scenario(frame, layer, STATES, SIZES) for layer in ("guided", "standard", "expert", "author")}
    pick = [q for q in STATES if q[0] in ("flow_full", "proc", "arch", "results_rec2", "run_running", "run_job", "run_eval")]
    for pal in ("forest", "teal", "olive"):
        files["sc_pal_" + pal] = scenario(frame, "standard", pick, SIZES[:1], pal)
    steps = [{"name": "in", "eval": "(window.__dc.inst._enter(),1)", "wait": 1500}]
    for t in tours:
        steps.append({"name": t["id"] + "_start", "eval": "(window.__dc.inst._tourStart('%s'),1)" % t["id"], "wait": 500})
        for i, s in enumerate(t["steps"]):
            if s.get("action"):
                steps.append({"eval": "(document.querySelector('[data-tour=\"tour-do\"]')||{click(){}}).click()", "wait": 700})
            steps.append({"name": "%s_%02d" % (t["id"], i + 1), "screenshot": True, "audit": True, "wait": 100,
                          "check": {"exists": ["tour:" + s["target"]] if s["target"] not in ("settings-layer-standard",) and not s.get("action") else []}})
            steps.append({"eval": "(document.querySelector('[data-tour=\"tour-%s\"]')||{click(){}}).click()" % ("end" if i == len(t["steps"]) - 1 else "next"), "wait": 450})
    files["sc_tours"] = {"frame": frame, "sizes": ["1440x900"], "props": {"layer": "guided", "palette": "rose"}, "steps": steps}
    for name, sc in files.items():
        with open(os.path.join(out, name + ".json"), "w", encoding="ascii", newline="\n") as fh:
            json.dump(sc, fh, indent=1)
            fh.write("\n")
    print(len(files), "scenarios;", len(STATES), "states;", len(steps), "tour steps")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
