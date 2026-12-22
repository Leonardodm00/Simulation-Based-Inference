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
      "The small disc on each circle says where the step stands, by its colour: Done, Flagged, Blocked or Not run.",
      "Point at a step to read its state in words. The states here are an example project's, and they follow what you do: add a source, run the stages, "
      "run the inference.",
      "Four states: Done, Flagged, Blocked (always with the step that blocks it), Not run. With Explanations on, the i under the flowchart "
      "shows the four marks with their names.",
      "A step is blocked only by a step of the same workflow; the reason names it."),
    S("step-results", "Its substeps",
      "Point at Results (or move the focus to it with the Tab key): the circle grows a little and a dot appears on its outline for each of its substeps, "
      "each holding its own icon, listed above it; the step's reason appears under the flowchart.",
      "Results has three substeps, each opening a layout of its own: the network diagnostics, the posteriors and the embeddings. Each dot takes the colour "
      "of its state, as the steps' marks do.",
      "The dots start at the top and go clockwise in the substeps' order. A step is done when all its substeps are, needs attention when one of them does, "
      "and is blocked when it cannot start.",
      "Point at each step in turn to read the whole project's state.", "hovResults", "hovResults"),
    S("workflows-open", "The workflows' menu",
      "Press the workflow's name at the top right, beside Project file: the menu of the workflows opens.",
      "It lists every workflow with its number of steps, then the page on how preprocessing works.",
      "It closes on Escape, on a click outside and on its own button, as the settings do.",
      "Open it.", "openWf", "wfOpen"),
    S("workflows", "The workflows",
      "Choose Full pipeline, with training.",
      "A workflow is a chain of steps, as long as the analysis needs: from 1 step to 6.",
      "Infer from a recording 3, Full pipeline 6, Diagnose a model 3, Process a recording 1.",
      "Choose the full pipeline.", "wfFull", "wfFull"),
    S("layouts-open", "The Layouts menu",
      "Press Layouts at the top.",
      "It leads to every layout of the tool, the same list in every layout.",
      "Escape or a click outside closes it, and the focus returns to its button.",
      "Open it.", "openLay", "lmOpen"),
    S("layouts-menu", "Where the page leads",
      "The layouts: Processing, Neuronal dynamics, Network diagnostics, Posteriors, Embeddings, and the model builder. Close the menu to go on.",
      "The network diagnostics, the posteriors and the embeddings are also opened from the Results step.",
      "Each is a link to its frame.",
      "Each step also leads to its own layout: Processing to Processing, Architecture to the model builder.", "closeLay", "lmClosed"),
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
    S("pf-where", "Where the file is",
      "The project file is project.json, in the project's folder.",
      "Every project has its project file. To start from a project file you already have, use Open a project in the project menu.",
      "The path is the project's folder followed by project.json.",
      "There is no Load step: the sources and the model file are named in the steps that use them."),
    S("pf-tree", "The project's folder",
      "Everything the tool writes on this computer goes into the project's folder.",
      "The configuration, the processed traces of each batch, the analyses, the results, the exports, the job files and the logs each have their folder.",
      "The folder names are proposed, not built. The recordings, the simulations and the model are read where they are, never copied.",
      "Each batch's folders are named by its label."),
    old("start", "Close the panel"),
    old("start", "Open the list of tutorials",
        expert="The list is the frame's tour file; together the tours cover every step, panel, settings window, the settings menu and the layouts editor.",
        author="The tutorials follow the layer you choose: the same steps, with more detail at each layer."),
    old("start", "The list of tutorials",
        standard="Each entry gives its title, what it covers, the minutes and the number of steps. The texts follow your layer.",
        expert="Twelve tours; their steps are written out, at the standard level, in the tutorial page beside this frame."),
]))

# ---------------------------------------------------------------- 1b. projects (D-242, V16.5)
TOURS.append(tour("projects", "Projects",
                  "The project menu, a new project with its name and its path, opening a project, closing it and the page with no project.", 4, [
    S("project-open", "Start",
      "Press Do it for me to start from the example project.",
      "Starts from the flowchart of Infer from a recording, the example project open.",
      "Sets step flow, the example project and its two recent ones.",
      "Start.", "setup_projects", "ready_projects"),
    S("project-open", "The project",
      "The project's name is at the top left. Press it.",
      "A project is a name and a folder: every file the tool makes on this computer goes into that folder.",
      "The control sits where the workflow control used to; the workflow is now at the right, beside Project file.",
      "Open the menu.", "openPj", "pjOpen"),
    S("project-menu", "The project menu",
      "The current project with its folder, the recent projects, then New project, Open a project and Close the project.",
      "Choosing a recent project switches to it.",
      "It closes on Escape, on a click outside and on its own button, as the other menus do.",
      "Every path here is an example path."),
    S("menu-data", "The data shown",
      "The project menu also chooses what the screens show: the example, or the @synth@.",
      "The tutorials switch to the synthetic data themselves.",
      "Every name and number of the example is a placeholder.",
      "The example will be read from the kit's shared example project."),
    S("pj-new", "New project",
      "Press New project.",
      "A small dialog: two fields are required, the rest can wait.",
      "The focus stays inside the dialog; Escape closes it.",
      "Open it.", "newPj", "dlgNew"),
    S("project-new", "The dialog",
      "Two fields are required, the name and the path; everything below them can be set later.",
      "Create stays disabled until the two are right; pressing it then names the first field that is not.",
      "Tab and Shift+Tab stay inside the dialog; Escape closes it.",
      "Fill it in."),
    S("pn-name", "The name",
      "Type a name. Do it for me types slices_2026.",
      "An empty name, or one that is not a valid folder name, is refused and the dialog says why.",
      "Not allowed: / \\ : * ? \" < > |, a space at either end, more than 64 characters.",
      "The name becomes the folder's name.", "nfName", "nfName"),
    S("pn-path", "The path",
      "Type the path where the project is created. Do it for me types /home/you/sbi-projects.",
      "A folder that already exists and holds something is refused.",
      "The list is an example; in the application the tool lists the folders.",
      "The path must be absolute.", "nfPath", "nfPath"),
    S("pn-dirs", "Or choose a folder",
      "The folders the tool sees; a click on one puts it in the path.",
      "Those marked project.json already hold a project.",
      "In the application the tool's server lists the folders; here the list is an example.",
      "Choose one, or keep the path typed."),
    S("pn-will", "What will be created",
      "The dialog shows the folder it will create.",
      "Here /home/you/sbi-projects/slices_2026/.",
      "Create is enabled by the name and the path alone.",
      "Nothing is created until you press Create."),
    S("pn-optional", "What can wait",
      "The recordings, the simulations, the model file and the route are optional: they can be set later.",
      "Each step whose paths are missing will say not set and ask for them in its own window.",
      "The sources are the same labelled lists as in the steps.",
      "Leave them empty."),
    S("pn-create", "Create",
      "Press Create.",
      "The new project opens; its steps are not started.",
      "The previous project goes into the recent ones.",
      "Create it.", "createPj", "created"),
    S("flow", "Not set",
      "Each step that needs a path the project does not have yet is not started, and says not set.",
      "Point at a step to read it; open it to add what it needs.",
      "Nothing is blocked by a missing optional path except the steps that need it.",
      "The states follow what you add."),
    S("project-open", "Open a project",
      "Open the project menu again.",
      "Then Open a project.",
      "The same menu.",
      "Open it.", "openPj", "pjOpen"),
    S("pj-open", "Open a project",
      "Press Open a project.",
      "Choose the folder of a project: it must hold a project.json.",
      "The folder list marks the projects.",
      "Open the dialog.", "openPjDlg", "dlgOpen"),
    S("po-dirs", "A folder without a project file",
      "Choose scratch: it holds no project file. Do it for me chooses it.",
      "A folder without a project file is refused, with the reason.",
      "The dialog then offers to create a new project from a project file instead.",
      "Choose it.", "ofScratch", "ofScratch"),
    S("po-offer", "From a project file",
      "If you already have a project file, start a new project from it here.",
      "Its name and path are asked as for any new project; every part is then read from the file.",
      "This replaces the switch the Project file panel used to have.",
      "Read it."),
    S("project-openexisting", "Close the dialog",
      "Press Escape, or Do it for me.",
      "The focus returns to the project control.",
      "Nothing is opened.",
      "Close it.", "closeDlg", "dlgClosed"),
    S("project-open", "Close the project",
      "Open the project menu once more.",
      "Then Close the project.",
      "The same menu.",
      "Open it.", "openPj", "pjOpen"),
    S("pj-close", "Close the project",
      "Press Close the project.",
      "With no project open the page has no steps.",
      "The project goes into the recent ones.",
      "Close it.", "closeProj", "noProj"),
    S("no-project", "No project",
      "In the place of the steps: New project and Open a project.",
      "And the recent projects below them.",
      "The project control at the top still opens the menu.",
      "Choose what to do."),
    S("np-recent", "A recent project",
      "Choose the example project in the recent ones. Do it for me chooses it.",
      "It opens with its steps.",
      "Choosing a recent project switches to it.",
      "Choose it.", "pickRecent", "projBack"),
]))

# ---------------------------------------------------------------- 2. the Processing step
TOURS.append(tour("proc", "The Processing step",
                  "The sources of the recordings and their labels, one recording at a time, the settings of the step, and the Processing layout it opens.", 4, [
    S("proc", "Open the Processing step",
      "Press Do it for me to open Processing, with no source yet.",
      "Opens Processing in Infer from a recording, at the guided layer, with no source of recordings.",
      "Sets step proc, workflow infer, the lists of sources empty, the first recording selected.",
      "Opens Processing.", "setup_proc", "ready_proc"),
    S("proc", "One step for the recording",
      "The recording, its regions and its preprocessing are one step. Its work is done in the Processing layout.",
      "The Processing layout shows the data -- voltage traces, raster, probe -- and draws the spikes, the bursts, the regions and the windows on them.",
      "This window names the data and opens the layout; it computes nothing itself.",
      "With a loaded model the preprocessing is the model's and is read only."),
    S("src-recs", "Add a source",
      "Press Add a source and choose a folder. Do it for me adds the first one of the list.",
      "A source is a folder (or a file) of recordings. Its label is the folder's name until you change it.",
      "The key is data.recordings[], a list of {label, path}: proposed, not read by the pipeline yet.",
      "With the @synth@ each cohort's bank is a source.", "addRec0", "recs1"),
    S("src-recs", "Another one",
      "Add a second source. Do it for me adds the next folder.",
      "There is no limit: the list scrolls.",
      "Each row shows what was found in it; the listing here is illustrative.",
      "Up, down and remove sit at the end of each row.", "addRec1", "recs2"),
    S("src-recs", "A label",
      "Click the first label and rename it R0. Do it for me renames it.",
      "The label names the batch everywhere after: the counts, the Summary, the folders of what is saved.",
      "Enter keeps it, Escape gives it up.",
      "Rename it.", "renameRec", "renamed"),
    S("src-recs", "One label, one source",
      "Try to give the second source the same label. Do it for me tries.",
      "A label already used in the project is refused, and the row says why.",
      "Labels are unique among the recordings' and the simulations' sources together.",
      "Try it.", "dupRec", "dupRefused"),
    S("same-recs", "The same settings for all",
      "All sources are processed with the same settings.",
      "There is no per-source setting anywhere.",
      "The settings are the Processing layout's, one set for the project.",
      "That is the rule."),
    S("src-recs", "What a source is",
      "Press the i beside Add a source.",
      "Every value and input has its explanation, at the detail of your layer.",
      "The explanation opens beside its i.",
      "Press the i.", "ex_data_folder_recordings", "ex_data_folder_recordings"),
    S("explain-panel", "The explanation",
      "What the sources of the recordings are, at the guided layer.",
      "More layers add what it works with, what it changes and typical values.",
      "Expert adds the formulas, the range in the code and where the code reads it.",
      "Author adds what the bundle records and what must match."),
    S("pop-close", "Close the explanation", "Close it.", "Close the panel.", "State ex.", "Close it.", "closeEx", "exClosed"),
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
                  "The sources of the simulations and the simulated data of the full pipeline, with the synthetic project's numbers.", 2, [
    old("jobs", "Open the Simulation step",
        standard="Switches to the workflow Full pipeline, with training, and opens Simulation, with no source of simulations yet.",
        expert="Sets workflow full, step sim, the list of the simulations' sources empty."),
    old("jobs", "The simulated data"),
    S("src-sims", "Add the simulations",
      "Press Add a source and choose a folder of simulations. Do it for me adds the first one.",
      "The simulations are a list of labelled sources too: the tool lists them and reads them on demand.",
      "The key is data.simulations[], a list of {label, path}: proposed.",
      "With the @synth@ it is the simulated bank.", "addSim0", "sims1"),
    S("same-sims", "The same settings for all",
      "All sources are processed with the same settings.",
      "A second bank is added the same way; its label names it.",
      "No setting belongs to one bank.",
      "That is the rule."),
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
      "Explanations are off at first, in every frame.",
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
        if st["target"] == "explain-close":   # the kit's popover (kitPopover): its close button
            st["target"] = "pop-close"
        for L in L4:
            st["text"][L] = st["text"][L].replace("The panel on the right explains", "The panel explains")
        if st["target"] == "settings-btn":
            st["target"] = "settings-open"
            name = st["action"].split("_")[1]
            st["text"]["guided"] = "Open Settings at the top right, choose %s under Layer, then close the menu." % name.capitalize()
        # D-246 (U1, B): the run's progress is the kit's stepper; the two steps on it say what the stepper shows
        if tid == "runlocal" and st["target"] == "rs-progress" and st["title"] == "The parts of a step":
            st["text"] = {"guided": "Each dot is one part of a step; the line fills as the parts finish.",
                          "standard": "The parts are grouped under their step: the running one turns, the finished ones are filled.",
                          "expert": "The running part shows its elapsed time; the time of the whole run is under the list.",
                          "author": "The kit's stepper, as in every layout: one dot per part, in run order."}
        elif tid == "runlocal" and st["target"] == "rs-progress" and st["title"] == "The log":
            st["title"] = "The run's record"
            st["text"] = {"guided": "A finished part keeps its filled dot.",
                          "standard": "Point at a dot: its name, its state and how long it took.",
                          "expert": "Each dot's label holds the part's state and its time; the total is under the list.",
                          "author": "The same record feeds every level of detail."}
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
      "The batches, the contents and what is saved, on one page.",
      "It is ready once the networks are there.",
      "The tutorial Summary and saving goes through it.",
      "Export it when the results are read."),
]))

# ---------------------------------------------------------------- 9b. the Summary and saving (D-242, V16.4)
TOURS.append(tour("summary", "Summary and saving",
                  "Which batches, how they are shown, which contents, and the export sets with what each will write.", 3, [
    S("summary", "Open the Summary",
      "Press Do it for me to open the Summary of the example project.",
      "Opens Summary in Infer from a recording, with the project's batches and one export set.",
      "Sets step summary, the example sources and export set.",
      "Opens it.", "setup_summary", "ready_summary"),
    S("sum-batches", "Which batches",
      "All the batches, or some by their labels. Do it for me leaves one out.",
      "The labels are the sources' labels.",
      "Key summary.batches, proposed.",
      "Choose.", "sumBatch", "sumBatch"),
    S("sum-show", "How they are shown",
      "Pooled, side by side by label, or both. Do it for me chooses both.",
      "Pooled shows the batches together as one.",
      "Key summary.show, proposed.",
      "Choose.", "sumBoth", "sumBoth"),
    S("sum-contents", "Which contents",
      "One row per kind of result the project holds.",
      "A kind not computed yet is shown faded and cannot be chosen.",
      "Key summary.contents, proposed.",
      "Choose what the page shows."),
    S("save", "Save",
      "Under Save, one or more named export sets.",
      "Add an export set makes a new one; each has its own tab.",
      "Key export.sets[], proposed.",
      "A set is saved only when you press Save."),
    S("set-editor", "An export set",
      "Its name, its batches, its contents and the format of each kind of file.",
      "Figures in PNG, SVG or PDF; tables in CSV or Parquet; arrays in NPZ or HDF5. With the configuration and the project file, or not.",
      "Every choice is written under export.sets[], proposed.",
      "The formats are proposals."),
    S("set-dest", "Where it is written",
      "By default in the project's folder, under exports and the set's name. Do it for me chooses Elsewhere.",
      "Elsewhere is the one case in which the tool writes outside the project's folder, and it says so.",
      "Key export.sets[].destination, proposed.",
      "Choose.", "destOut", "destOut"),
    S("set-tree", "What it will write",
      "Before anything is saved, the set shows what it will write.",
      "The labels are folders; pooled results have their own folder.",
      "Network diagnostics and the configuration belong to the whole project, not to one batch.",
      "Press Save when it is right."),
]))

# ---------------------------------------------------------------- 11. the settings menu
TOURS.append(tour("settings", "Settings",
                  "The settings menu: the layer, the explanations, the motion and the palette, the same in every layout.", 3, [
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
    S("settings-layer-standard", "Layer",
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
      "Off is the default.",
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
    S("settings-palette-teal", "Palette",
      "Choose another palette.",
      "Two light palettes, Forest and Teal, and two dark ones, Rose and Olive.",
      "Text pairs are at least 4.5:1 in every palette.",
      "Choose a palette.", "nextPal", "palChanged"),
    # D-280: the Front page section is removed from the settings (the opening logo again, the opening's variants)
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
# D-280: the editor is no longer reached from the settings (its item is removed): its tour is not offered
# TOURS.append(t)

import re


def words(x, run):
    """D-246: one name per thing -- Processing (not the Processing layout), This computer / The HPC, steps (never stages) of a
    run, Run (never Start), Done (never passed), Not run (never not started)."""
    x = re.sub(r"[Tt]he Processing layout|Processing layout", "Processing", x)
    x = x.replace("not started", "not run").replace("Not started", "Not run").replace("needs attention", "Flagged")
    if run:
        x = re.sub(r"\bhave passed\b", "are done", x); x = re.sub(r"\bhas passed\b", "is done", x); x = re.sub(r"\bas passed\b", "as done", x)
        x = x.replace("to pass", "to finish"); x = re.sub(r"\bpassed\b", "done", x)
        x = re.sub(r"\bPress Start\b", "Press Run", x); x = re.sub(r"\bStart the\b", "Run the", x); x = re.sub(r"\bstart the\b", "run the", x)
        x = x.replace("On a cluster", "The HPC").replace("on a cluster", "on the HPC").replace("a cluster", "the HPC").replace("On this computer", "This computer")
        x = re.sub(r"\bstages\b", "steps", x); x = re.sub(r"\bstage\b", "step", x); x = re.sub(r"\bStages\b", "Steps", x); x = re.sub(r"\bStage\b", "Step", x)
        x = x.replace("Choose the HPC", "Choose the HPC")
    return x


for tt in TOURS:
    run = tt["id"] in ("runlocal", "runcluster")
    tt["title"], tt["about"] = words(tt["title"], run), words(tt["about"], run)
    for st in tt["steps"]:
        st["title"] = words(st["title"], run)
        for L in L4:
            st["text"][L] = words(st["text"][L], run)

OUT = {"frame": "Main", "data": OLD["data"], "tours": TOURS}
text = json.dumps(OUT, indent=1, ensure_ascii=True)
with io.open(os.path.join(HERE, "main.tours.json"), "w", encoding="ascii", newline="\n") as fh:
    fh.write(text + "\n")
print("main.tours.json", len(TOURS), "tours,", sum(len(t["steps"]) for t in TOURS), "steps")
