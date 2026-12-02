#!/usr/bin/env python3
"""The front page's tours after D-232 (the viewer reworked): writes main.tours.json beside this file.

The tours of D-202 (frames/tours/main.tours.json) are the starting point; the steps that survive keep their texts, with
the settings menu (V1) in place of the general settings; the tours of the steps that are gone (Load, Recording, Regions,
Preprocessing) become one tour of the Processing step; the start tour gains the steps' states, the workflows and the
destinations; the architecture tour shows the search's ranges and loses the arms; the settings tour walks the new menu.
The written page (main.md) is made from the result by gen3.py. ASCII only."""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
# the D-202 tours, as committed before D-232 (frames/tours/main.tours.json has since become this script's output)
import subprocess
OLD = json.loads(subprocess.check_output(["git", "show", "782279b:docs/tool/prototype/frames/tours/main.tours.json"], cwd=HERE).decode("utf-8"))
L4 = ("guided", "standard", "expert", "author")


def S(target, title, g, s, e, a, action=None, expect=None):
    out = {"target": target, "title": title, "text": dict(zip(L4, (g, s, e, a)))}
    if action:
        out["action"] = action
    if expect:
        out["expect"] = expect
    return out


def old(tid, title, **over):
    """A step of the D-202 tours, its texts kept; `over` replaces target, action, expect or a layer's text."""
    t = [x for x in OLD["tours"] if x["id"] == tid][0]
    st = json.loads(json.dumps([x for x in t["steps"] if x["title"] == title][0]))
    for k, v in over.items():
        if k in L4:
            st["text"][k] = v
        elif v is None:
            st.pop(k, None)
        else:
            st[k] = v
    return st


def menu_layer(name, tid, title):
    """A step that changes the layer through the settings menu and closes it (action layer_<name>)."""
    st = old(tid, title, target="settings-open")
    st["text"]["guided"] = "Open Settings at the top right, choose %s under Layer, then close the menu." % name.capitalize()
    return st


def tour(tid, title, about, minutes, steps):
    return {"id": tid, "title": title, "about": about, "minutes": minutes, "steps": steps}


TOURS = []

# ---------------------------------------------------------------- 1. getting started
TOURS.append(tour("start", "Getting started",
                  "The tutorial data, the flowchart and the state of each step, the workflows, the layouts the page leads to, moving between steps, "
                  "the project file and where the tutorials live.", 4, [
    old("start", "Load the tutorial data",
        standard="Do it for me switches the data source to the @synth@, the guided layer, the workflow Infer from a recording and the whole flowchart.",
        expert="Sets src = synth, layer = guided, workflow infer, step flow, the example states at their start, with every window closed. The values of the source "
               "are read from the synthetic project's configuration when this frame is generated."),
    old("start", "What the tutorial data are"),
    S("flow", "The flowchart",
      "The analysis is a chain of steps, from the recording to the results. This workflow has 3 steps.",
      "Each circle is a step with its own window; the workflow, chosen in the workflows' menu at the top, decides which steps appear and in which order.",
      "The steps of Infer from a recording: Processing, Results, Summary. The full pipeline adds Simulation, Architecture and Run; the search and the "
      "training are the architecture step's, and set in the model builder.",
      "A model author mostly works in Full pipeline, with training, which has 6 steps; the others use a model file."),
    S("flow-states", "The state of each step",
      "The small mark on each circle says where the step stands: a tick when it is done, an exclamation mark when it needs you, a padlock when another step "
      "must come first, a dashed ring when it has not started.",
      "The marks differ by their shape, not only by their colour. The states here are an example project's, and they follow what you do: name a folder, "
      "run the stages, run the inference.",
      "Four states: done, needs attention, blocked (always with the step that blocks it), not started. With Explanations on, the i under the flowchart "
      "shows the four marks with their names.",
      "A step is blocked only by a step of the same workflow; the reason names it."),
    S("step-results", "Its substeps",
      "Point at Results (or move the focus to it with the Tab key): the circle grows a little and a dot appears on its outline for each of its substeps, "
      "listed above it with their icons; the step's reason appears under the flowchart.",
      "Results has three substeps, each opening a layout of its own: the network diagnostics, the posteriors and the embeddings. Each dot uses the same marks "
      "as the steps.",
      "The dots start at the top and go clockwise in the substeps' order. A step is done when all its substeps are, needs attention when one of them does, "
      "and is blocked when it cannot start.",
      "Point at each step in turn to read the whole project's state.", "hovResults", "hovResults"),
    S("workflows-open", "The workflows' menu",
      "Press the workflow's name at the top left: the menu of the workflows opens.",
      "It lists every workflow with its number of steps, then the layouts this page leads to.",
      "It closes on Escape, on a click outside and on its own button, as the settings do.",
      "Open it.", "openWf", "wfOpen"),
    S("dests", "Where the page leads",
      "The layouts this page opens: the Processing layout, the model builder, the explanation of preprocessing, and the results' three layouts.",
      "The network diagnostics, the posteriors and the embeddings each have a layout of their own, also opened from the Results step.",
      "Each is a link to its frame: Processing, Builder, Preprocess, Diagnostics, Posteriors, Embeddings.",
      "Each step also leads to its own layout: Processing to the Processing layout, Architecture to the model builder."),
    S("workflows", "The workflows",
      "Choose Full pipeline, with training.",
      "A workflow is a chain of steps, as long as the analysis needs: from 1 step to 6.",
      "Infer from a recording 3, Full pipeline 6, Diagnose a model 3, Process a recording 1.",
      "Choose the full pipeline.", "wfFull", "wfFull"),
    S("step-proc", "Open the first step",
      "Click the first circle, Processing.",
      "Opening a step condenses the flowchart into a row of dots at the top, so the step's window has the room. Each dot keeps its state's mark.",
      "A step is opened by setting the step key; the dots keep their order and the current one is filled.",
      "Open Processing: the recording, its regions and its preprocessing are one step.", "go_proc", "at_proc"),
    old("start", "The step bar",
        expert="The title reads 'i of n' and the step's name; Settings appears only for the steps that have settings (Processing)."),
    old("start", "Go to the next step", action="next", expect="at_sim",
        standard="Next opens the following step of the workflow: here, Simulation.", author="Press Next to reach Simulation."),
    old("start", "Back to the whole flow"),
    old("start", "The project file",
        author="A model author can load a finished file in this panel instead of building it step by step."),
    S("pf-panel", "Parts set and open",
      "The parts the example project has set, and those still open until a step writes them.",
      "In a workflow that loads a model file, the preprocessing, the architecture and the training come from that file.",
      "A part that the workflow does not need is shown as not needed (for example, where it runs, when nothing is trained).",
      "The file the cluster route writes uses the pipeline's configuration keys."),
    S("pf-switch", "If you have a project file",
      "If you already have a project file, turn this switch on: every part is then read from it.",
      "Loading a file is offered, never required; without one, each step writes its part.",
      "The switch sets every part to 'from your project file'.",
      "There is no Load step: the folders and the model file are named in the steps that use them.", "pfileOn", "pfile"),
    old("start", "Close the panel"),
    old("start", "Open the list of tutorials",
        expert="The list is the frame's tour file; together the tours cover every step, panel, settings window, the settings menu and the layouts editor.",
        author="The tutorials follow the layer you choose: the same steps, with more detail at each layer."),
    old("start", "The list of tutorials",
        standard="Each entry gives its title, what it covers, the minutes and the number of steps. The texts follow your layer.",
        expert="Twelve tours; their steps are written out, at the standard level, in the tutorial page beside this frame."),
]))

# ---------------------------------------------------------------- 2. the Processing step
TOURS.append(tour("proc", "The Processing step",
                  "The folder of the recordings, one recording at a time, the settings of the step, and the Processing layout it opens.", 3, [
    S("proc", "Open the Processing step",
      "Press Do it for me to open Processing, with no folder named yet.",
      "Opens Processing in Infer from a recording, at the guided layer, with the folder of the recordings not yet named.",
      "Sets step proc, workflow infer, no folder named, the first recording selected.",
      "Opens Processing.", "setup_proc", "ready_proc"),
    S("proc", "One step for the recording",
      "The recording, its regions and its preprocessing are one step. Its work is done in the Processing layout.",
      "The Processing layout shows the data -- voltage traces, raster, probe -- and draws the spikes, the bursts, the regions and the windows on them.",
      "This window names the data and opens the layout; it computes nothing itself.",
      "With a loaded model the preprocessing is the model's and is read only."),
    S("file-recs", "Name the folder of the recordings",
      "Click the card to name the folder of the recordings.",
      "Recordings are given as a folder: the tool lists what it holds and reads a recording on demand, never the whole folder.",
      "Naming the folder sets the step's state to done in this example.",
      "With the @synth@ the folder is the synthetic banks' folder, and each cohort is read as a recording.", "pickRecs", "loadedRecs"),
    S("file-recs", "What the tool lists",
      "The tool lists what it finds in the folder.",
      "The listing here is illustrative: the synthetic project's folder layout, as its bank builder writes it.",
      "Listing a folder inside the tool is proposed, not built.",
      "The cohorts' banks hold one shard each."),
    S("file-recs", "What this folder is",
      "Press the i under the card.",
      "Every value and input has its explanation, at the detail of your layer.",
      "The explanation opens in the panel on the right.",
      "Press the i.", "ex_data_folder_recordings", "ex_data_folder_recordings"),
    S("explain-panel", "The explanation",
      "What the folder is, at the guided layer.",
      "More layers add what it works with, what it changes and typical values.",
      "Expert adds the formulas, the range in the code and where the code reads it.",
      "Author adds what the bundle records and what must match."),
    S("explain-close", "Close the explanation", "Close it.", "Close the panel.", "State ex.", "Close it.", "closeEx", "exClosed"),
    S("proc-recs", "Select a recording",
      "Select the second recording.",
      "One recording at a time: settings are set, and seen at work, on the one selected.",
      "With the @synth@ the recordings are the cohorts R0 and R3; R3 was built with a deliberate gap from the simulator.",
      "Select R3.", "pickRec1", "rec1"),
    S("step-settings", "The settings of the step",
      "Press Settings in the step bar.",
      "Every setting of the step in one window: the spike detection, the regions and the preprocessing, each read only here.",
      "They are set in the Processing layout, or come with the model file; the window says which for each.",
      "Open the settings.", "openCfg", "cfgOpen"),
    S("cfg-sheet", "How a setting works",
      "Press How it works on Excluded electrodes.",
      "Three texts: what it does, what it works with, what it changes.",
      "The excluded electrodes are treated like electrodes below the rate threshold: they enter no region.",
      "Read how it works.", "info4", "info4"),
    S("cfg-close", "Close the settings", "Close the settings.", "Close the window.", "State cfg.", "Close it.", "closeCfg", "cfgClosed"),
    S("proc-link", "The Processing layout",
      "Open the Processing layout opens the layout where the recording is processed.",
      "It is a separate screen with its own tutorials.",
      "A link to the frame Processing.",
      "Open it to set the processing of a model."),
    old("prep", "How preprocessing works",
        guided="How preprocessing works opens the explanation of each stage of the preprocessing, a separate screen.") if any(
        x["title"] == "How preprocessing works" for t in OLD["tours"] if t["id"] == "prep" for x in t["steps"]) else
    S("prep-link", "How preprocessing works", "It explains each stage of the preprocessing.", "A separate screen.", "A link to the frame Preprocess.", "Open it."),
]))

# ---------------------------------------------------------------- 4. simulation, search, training
TOURS.append(tour("jobs", "Simulation",
                  "The folder of the simulations and the simulated data of the full pipeline, with the synthetic project's numbers.", 2, [
    old("jobs", "Open the Simulation step",
        standard="Switches to the workflow Full pipeline, with training, and opens Simulation, with no folder named yet.",
        expert="Sets workflow full, step sim, no folder named."),
    old("jobs", "The simulated data"),
    S("file-sims", "Name the folder of the simulations",
      "Click the card to name the folder of the simulations.",
      "The simulations are a folder too: the tool lists them and reads them on demand.",
      "With the @synth@ it is the simulated bank: 20 shards, each with its record, and the bank's record.",
      "Naming it sets the step's state to done in this example.", "pickSims", "loadedSims"),
]))

# ---------------------------------------------------------------- 5. the architecture
TOURS.append(tour("arch", "The model's architecture",
                  "The drawing of the encoder and the flow, read only; the search's ranges, read only; the explanations in the settings; the routes to the "
                  "model builder for a set-up and for a loaded model.", 5, [
    old("arch", "Open the Architecture step", expert="Sets workflow full, step arch, the drawing at the top, explanations on."),
    old("arch", "The joint model",
        author="The drawing is one illustrative model of the space; the model builder shows the smallest and the largest."),
    S("arch-ranges", "The search's ranges",
      "Where the networks are searched and trained, the left column shows the search's ranges: Encoder, Flow, Training. Nothing can be changed here.",
      "Each line gives the name, the range from its minimum to its maximum, and its unit or scale. They are the synthetic project's: its overrides on the "
      "code's default ranges for ten parameters.",
      "The ranges come from the model builder's own space: default_joint_space for the project's shape, then the overrides as apply_overrides applies them.",
      "Ranges are set only in the model builder."),
    S("arch-ranges", "A range's explanation",
      "Click Learning rate in the left column.",
      "Its explanation opens under the drawing; the range itself is not changed.",
      "Every line is a button that shows its explanation, nothing else.",
      "Click a range.", "pickRange", "pickedRange"),
    menu_layer("expert", "model", "The expert level"),
    S("arch-ranges", "The loss terms",
      "At the expert layer the column adds the ranges of the training's two loss terms.",
      "The metric term is searched by @A2@ only and the replicate term by @A5@ only.",
      "Their ranges come from the same space, with the campaigns' pins.",
      "They are the values the search's configuration block writes."),
    S("arch-gp", "The GP's search",
      "Under the drawing: the GP's budget, 20 trials at random, then 4 rounds of 10.",
      "At the expert layer also the trials at once, the time limit, the seeds and the tuner's anchors.",
      "Every row is a key of the configuration, named on hover; a key the project leaves empty reads not set.",
      "Read only: the search is set in the model builder."),
    S("arch-training", "Training, computed",
      "Point at Trials per search: its formula appears under the two blocks.",
      "Trials per search, searches, trials in all, members, final trainings, epochs, patience and batch size, all from the configuration.",
      "Trials per search = initial points + rounds x trials per round; trials in all = trials per search x searches; final trainings = members x searches.",
      "The steps per epoch are not shown: the configuration does not hold the number of training rows.", "fxTps", "fxTps"),
    old("arch", "Go inside the encoder"),
    old("arch", "Inside a stage"),
    old("arch", "The explanation of a part"),
    S("settings-open", "Hide the explanations",
      "Open Settings, turn Explanations off, then close the menu.",
      "The texts go; the drawing, its numbers and the part's title stay.",
      "One state key for the whole page, kept while the viewer is open.",
      "Turn the explanations off.", "xpOff", "xpOff"),
    S("settings-open", "Show them again",
      "Open Settings and turn Explanations on again.",
      "The texts of the selected part return.",
      "Explanations are on by default on this page.",
      "Turn them on.", "xpOn", "xpOn"),
    old("arch", "Back to the whole model"),
    old("arch", "Setting up a training",
        standard="The model builder is a separate screen: there the ranges of the search are set, with a slider of two heads for each.",
        expert="The route is a link to the frame Builder; this layout itself stays read only."),
    S("arch-hp", "A loaded model",
      "Press Do it for me: the workflow becomes Diagnose a model and Architecture opens.",
      "In a workflow that loads a model file, this layout draws that model and shows its values, not ranges.",
      "Sets workflow diag and step arch.",
      "Switch to Diagnose a model and open Architecture.", "wfDiag", "diag"),
    old("arch", "Inspected, not changed"),
]))

# ---------------------------------------------------------------- 6, 7. the Run step
for tid in ("runlocal", "runcluster"):
    t = json.loads(json.dumps([x for x in OLD["tours"] if x["id"] == tid][0]))
    for st in t["steps"]:
        if st["target"] == "settings-btn":
            st["target"] = "settings-open"
            name = st["action"].split("_")[1]
            st["text"]["guided"] = "Open Settings at the top right, choose %s under Layer, then close the menu." % name.capitalize()
    TOURS.append(t)

# ---------------------------------------------------------------- 8. the results (D-238, V9)
TOURS.append(tour("results", "Results",
                  "The model file, and the results' three layouts: the network diagnostics, the posteriors, the embeddings.", 3, [
    S("results", "Open the Results step",
      "Press Do it for me to open Results, with no model file chosen yet.",
      "Opens Results in Infer from a recording, the recording processed, no model file.",
      "Sets step results, workflow infer, the folder of the recordings named, no model file.",
      "Opens Results.", "setup_results", "ready_results"),
    S("file-model", "Choose the model file",
      "Click the card to choose the model file.",
      "A model file is one bundle: the trained networks, their card and their checks. In the full pipeline the networks come from the Run step instead.",
      "Every file of the bundle is checked by its digest when it is read.",
      "Choose it.", "pickModel", "loadedModel"),
    S("res-rdiag", "Network diagnostics",
      "The diagnostics of the encoder and of the NPE need only the networks: its layout can be opened now.",
      "Its own layout, a separate screen.",
      "A link to the frame Diagnostics.",
      "What the layout shows is grounded in the literature by its own implementer."),
    S("res-rpost", "Posteriors",
      "The posteriors need the networks and a processed recording. The inference's span and draws are set in their layout.",
      "Its own layout, a separate screen.",
      "A link to the frame Posteriors.",
      "The recording's windows go through the networks there."),
    S("res-remb", "Embeddings",
      "Where the recording's windows fall in the encoder's embedding: the same needs as the posteriors.",
      "Its own layout, a separate screen.",
      "A link to the frame Embeddings.",
      "Compared there with the simulated windows."),
    S("res-cards", "Without a recording",
      "Press Do it for me: the workflow becomes Diagnose a model, which has no Processing step.",
      "The diagnostics stay open; the posteriors and the embeddings are blocked and say what they wait for.",
      "Sets workflow diag and step results.",
      "A blocked substep names the step it waits for.", "wfDiagRes", "diagRes"),
    S("step-next", "Go to the summary",
      "Press Next: the summary comes after the results.",
      "Summary is the last step of every workflow that has results.",
      "Next moves one step along the workflow's list.",
      "Press Next.", "next", "at_summary"),
    S("summary", "Everything on one page",
      "The data, the networks and their settings, and the results, on one page to export.",
      "It is ready once the networks are there.",
      "Its figures are illustrative in this prototype.",
      "Export it when the results are read."),
]))

# ---------------------------------------------------------------- 11. the settings menu
TOURS.append(tour("settings", "Settings",
                  "The settings menu: the layer, the explanations, the motion and the palette, then the data shown and the opening logo.", 3, [
    S("settings-open", "Start",
      "Press Do it for me to start from the whole flow.",
      "Starts from the flowchart of Infer from a recording, at the guided layer.",
      "Sets step flow, explanations and motion on, and remembers the current palette.",
      "Start.", "setup_settings", "ready_settings"),
    S("settings-open", "Open the settings",
      "Press Settings at the top right. The current layer's name is written beside it.",
      "One menu holds what every layout shares: the layer, the explanations, the motion and the palette.",
      "Escape, a click outside the menu or the gear close it, and the focus returns to the gear; the arrow keys move through its items.",
      "Open it.", "openMenu", "menuOpen"),
    S("settings-layer", "Layer",
      "Choose Standard.",
      "Guided: the essentials. Standard: each window. Expert: every number. Author: building a model.",
      "The layer sets which panels each step shows, how much each explanation says, and the tutorials' texts.",
      "Choose Standard.", "menuLayer_standard", "menuLayer_standard"),
    S("settings-explain", "Explanations",
      "Turn Explanations off.",
      "With it off, the running texts go; labels, values and units stay, and every i still opens its explanation.",
      "One switch for the whole page.",
      "Turn them off.", "menuXpOff", "menuXpOff"),
    S("settings-explain", "Explanations on",
      "Turn Explanations on again.",
      "On is the default here.",
      "The switch's state is kept while the viewer is open.",
      "Turn them on.", "menuXpOn", "menuXpOn"),
    S("settings-motion", "Motion",
      "Turn Motion off.",
      "With it off nothing moves: no transition, no playback, and the opening logo stands still.",
      "As the system's reduced-motion setting does, for this page.",
      "Turn it off.", "menuMotionOff", "menuMotionOff"),
    S("settings-motion", "Motion on",
      "Turn Motion on again.",
      "The page moves again.",
      "On is the default.",
      "Turn it on.", "menuMotionOn", "menuMotionOn"),
    S("settings-palette", "Palette",
      "Choose another palette.",
      "Two light palettes, Forest and Teal, and two dark ones, Rose and Olive.",
      "Text pairs are at least 4.5:1 in every palette.",
      "Choose a palette.", "nextPal", "palChanged"),
    old("settings", "The data shown",
        author="The tutorials switch to the synthetic data themselves."),
    old("settings", "The opening logo"),
    S("settings-menu", "Close the settings",
      "Press Settings again, or Escape, or click outside the menu.",
      "The focus returns to the gear.",
      "Close it.",
      "Close it.", "closeMenu", "menuClosed"),
]))

# ---------------------------------------------------------------- 12. the layouts editor
t = json.loads(json.dumps([x for x in OLD["tours"] if x["id"] == "layouts"][0]))
for st in t["steps"]:
    for L in L4:
        st["text"][L] = (st["text"][L].replace("Single electrode", "Progress of the job").replace("general settings", "settings menu")
                         .replace("Inference", "Run").replace("the raster and the run", "the route"))
    if st.get("action") == "layInfer":
        st["action"], st["expect"] = "layRun", "layRun"
        st["text"]["guided"] = "Choose Run on the left."
t["about"] = "The layouts editor: what each step shows and in which order."
TOURS.append(t)

OUT = {"frame": "Main", "data": OLD["data"], "tours": TOURS}
text = json.dumps(OUT, indent=1, ensure_ascii=True)
with io.open(os.path.join(HERE, "main.tours.json"), "w", encoding="ascii", newline="\n") as fh:
    fh.write(text + "\n")
print("main.tours.json", len(TOURS), "tours,", sum(len(t["steps"]) for t in TOURS), "steps")
