# The viewer: tutorial

The viewer is the front page of the application: from it every step of an analysis is reached, with its state, and every layout is opened. This page follows the same tours as the interactive tutorials (the Tutorials button at the top of the viewer), step for step, so it can be read without them.

## The data the tutorials run on

The Synthetic tutorial data: the synthetic project, whose windows are simulated by the bench burst generator (100 neurons per well, windows of 180 s at 100 Hz) from 10 parameters with known true values; two synthetic cohorts, R0 (no gap) and R3 (gap 0.3), stand in for recordings.

The synthetic project is a test with known answers. Its windows are simulated by the bench burst generator, so the true parameters behind every window are known: the simulated arm draws 20,000 parameter vectors uniformly on the box of the 10 parameters, two wells each, one window of 180 s per well (40,000 windows). Each cohort stands in for a recording: 3 conditions x 9 donors x 2 wells x 6 windows = 324 windows; its parameters are recorded with it and withheld from training, which is how the project's evaluation checks the posteriors. Cohort R3 was built with a deliberate gap from the simulator. A window flagged by the gate is one whose embedding looks unlike those of simulated windows (p below 0.05).

The synthetic project has no probe, no electrodes and no spike detection: the raster shown with it is the viewer's own illustrative signal, and so are the posterior values and the counts of flagged windows. The screens say so where it applies.

To follow a tour by hand, open Settings and choose the synthetic tutorial data under Data shown. In the steps below, "Do it for me" in the interactive tour performs the step for you.

## Tour 1: Getting started

The tutorial data, the flowchart and the state of each step, the workflows, the layouts the page leads to, moving between steps, the project file and where the tutorials live. About 4 minutes.

1. **Load the tutorial data.** Do it for me switches the data source to the Synthetic tutorial data, the guided layer, the workflow Infer from a recording and the whole flowchart.
2. **What the tutorial data are.** The synthetic project is a test with known answers: its windows are simulated, so the true parameters behind every window are known. Two synthetic cohorts stand in for recordings. The bench burst generator simulates 100 neurons per well and pools them into one trace; 10 parameters set its bursts. The simulated arm has 20,000 parameter vectors; cohorts R0 (no gap) and R3 (gap 0.3) have 324 windows each, and their true parameters are recorded but withheld from training.
3. **The flowchart.** The analysis is a chain of steps, from the recording to the results. This workflow has 3 steps. Each circle is a step with its own window; the workflow, chosen in the workflows' menu at the top, decides which steps appear and in which order.
4. **The state of each step.** The small disc on each circle says where the step stands, by its colour: done, needs attention, blocked, or not started. Point at a step to read its state in words. The states here are an example project's, and they follow what you do: add a source, run the stages, run the inference.
5. **Its substeps.** Point at Results (or move the focus to it with the Tab key): the circle grows a little and a dot appears on its outline for each of its substeps, each holding its own icon, listed above it; the step's reason appears under the flowchart. Results has three substeps, each opening a layout of its own: the network diagnostics, the posteriors and the embeddings. Each dot takes the colour of its state, as the steps' marks do.
6. **The workflows' menu.** Press the workflow's name at the top right, beside Project file: the menu of the workflows opens. It lists every workflow with its number of steps, then the layouts this page leads to.
7. **Where the page leads.** The layouts this page opens: the Processing layout, the model builder, the explanation of preprocessing, and the results' three layouts. The network diagnostics, the posteriors and the embeddings each have a layout of their own, also opened from the Results step.
8. **The workflows.** Choose Full pipeline, with training. A workflow is a chain of steps, as long as the analysis needs: from 1 step to 6.
9. **Open the first step.** Click the first circle, Processing. Opening a step condenses the flowchart into a row of dots at the top, so the step's window has the room. Each dot keeps its state's mark.
10. **The step bar.** The bar shows where you are, a Settings button when the step has settings, and Back and Next. The dots after the current step are faded. Settings opens the settings of this step; Back and Next move along the workflow.
11. **Go to the next step.** Press Next. Next opens the following step of the workflow: here, Simulation.
12. **Back to the whole flow.** Press the button at the left of the dots to see the whole flowchart again. The whole flow returns with its labels and descriptions.
13. **The project file.** Press Project file at the top. It shows what the analysis has set so far. One file describes the whole project: the data, the preprocessing, the architecture and search, the training, and where it runs.
14. **Parts set and open.** The parts the example project has set, and those still open until a step writes them. In a workflow that loads a model file, the preprocessing, the architecture and the training come from that file.
15. **Where the file is.** The project file is project.json, in the project's folder. Every project has its project file. To start from a project file you already have, use Open a project in the project menu.
16. **The project's folder.** Everything the tool writes on this computer goes into the project's folder. The configuration, the processed traces of each batch, the analyses, the results, the exports, the job files and the logs each have their folder.
17. **Close the panel.** Close the panel. It opens from every step.
18. **Open the list of tutorials.** Tutorials, at the top, lists every tutorial of this screen. Open it. Each tutorial says what it covers, how long it takes and how many steps it has. Pick one to start it.
19. **The list of tutorials.** Pick a tutorial to start it. Each one starts by loading what it needs. Each entry gives its title, what it covers, the minutes and the number of steps. The texts follow your layer.

In more detail: The data source is a state of the viewer (`src`): with the synthetic tutorial data every value the synthetic project fixes is the project's own, read from its configuration (synth.json), its recorded-path evaluation (synth_rec_eval.json) and the bench generator's axis table when the frame is generated. The simulated arm draws theta uniformly on (0, 1)^10 with two wells per theta; each cohort has 3 conditions x 9 donors x 2 wells x 6 windows, one theta per donor drawn from its condition's distribution, recorded with the bank but withheld from training; R3 adds a range shift of the free axes, a drift and a contamination at gap severity pi = 0.3. The states of the steps are an example project's (illustrative): Processing is done when the list of the recordings' sources holds one, Simulation when the simulations' list does, Run when its three stages have passed; Results is blocked by Run until then, and Summary by Results.

## Tour 2: Projects

The project menu, a new project with its name and its path, opening a project, closing it and the page with no project. About 4 minutes.

1. **Start.** Starts from the flowchart of Infer from a recording, the example project open.
2. **The project.** The project's name is at the top left. Press it. A project is a name and a folder: every file the tool makes on this computer goes into that folder.
3. **The project menu.** The current project with its folder, the recent projects, then New project, Open a project and Close the project. Choosing a recent project switches to it.
4. **New project.** Press New project. A small dialog: two fields are required, the rest can wait.
5. **The dialog.** Two fields are required, the name and the path; everything below them can be set later. Create stays disabled until the two are right; pressing it then names the first field that is not.
6. **The name.** Type a name. Do it for me types slices_2026. An empty name, or one that is not a valid folder name, is refused and the dialog says why.
7. **The path.** Type the path where the project is created. Do it for me types /home/you/sbi-projects. A folder that already exists and holds something is refused.
8. **Or choose a folder.** The folders the tool sees; a click on one puts it in the path. Those marked project.json already hold a project.
9. **What will be created.** The dialog shows the folder it will create. Here /home/you/sbi-projects/slices_2026/.
10. **What can wait.** The recordings, the simulations, the model file and the route are optional: they can be set later. Each step whose paths are missing will say not set and ask for them in its own window.
11. **Create.** Press Create. The new project opens; its steps are not started.
12. **Not set.** Each step that needs a path the project does not have yet is not started, and says not set. Point at a step to read it; open it to add what it needs.
13. **Open a project.** Open the project menu again. Then Open a project.
14. **Open a project.** Press Open a project. Choose the folder of a project: it must hold a project.json.
15. **A folder without a project file.** Choose scratch: it holds no project file. Do it for me chooses it. A folder without a project file is refused, with the reason.
16. **From a project file.** If you already have a project file, start a new project from it here. Its name and path are asked as for any new project; every part is then read from the file.
17. **Close the dialog.** Press Escape, or Do it for me. The focus returns to the project control.
18. **Close the project.** Open the project menu once more. Then Close the project.
19. **Close the project.** Press Close the project. With no project open the page has no steps.
20. **No project.** In the place of the steps: New project and Open a project. And the recent projects below them.
21. **A recent project.** Choose the example project in the recent ones. Do it for me chooses it. It opens with its steps.

In more detail: A project is a name and a folder, <path>/<name>/ (proposed keys project.name and project.folder). Every file the tool generates on this computer is written in that folder: project.json, config/, processed/<label>/, analysis/<label>/, results/, exports/, jobs/ and logs/ (folder names proposed); the recordings, the simulations and the model are read where they are. New project refuses an empty name, a name that is not a valid folder name and a folder that exists with something in it; Create needs the name and the path only. Open a project refuses a folder without a project.json and offers to start a new project from a project file. The folders the dialogs list are illustrative: in the application the tool's server lists them.

## Tour 3: The Processing step

The sources of the recordings and their labels, one recording at a time, the settings of the step, and the Processing layout it opens. About 4 minutes.

1. **Open the Processing step.** Opens Processing in Infer from a recording, at the guided layer, with no source of recordings.
2. **One step for the recording.** The recording, its regions and its preprocessing are one step. Its work is done in the Processing layout. The Processing layout shows the data -- voltage traces, raster, probe -- and draws the spikes, the bursts, the regions and the windows on them.
3. **Add a source.** Press Add a source and choose a folder. Do it for me adds the first one of the list. A source is a folder (or a file) of recordings. Its label is the folder's name until you change it.
4. **Another one.** Add a second source. Do it for me adds the next folder. There is no limit: the list scrolls.
5. **A label.** Click the first label and rename it R0. Do it for me renames it. The label names the batch everywhere after: the counts, the Summary, the folders of what is saved.
6. **One label, one source.** Try to give the second source the same label. Do it for me tries. A label already used in the project is refused, and the row says why.
7. **The same settings for all.** All sources are processed with the same settings. There is no per-source setting anywhere.
8. **What a source is.** Press the i beside Add a source. Every value and input has its explanation, at the detail of your layer.
9. **The explanation.** What the sources of the recordings are, at the guided layer. More layers add what it works with, what it changes and typical values.
10. **Close the explanation.** Close it. Close the panel.
11. **Select a recording.** Select the second recording. One recording at a time: settings are set, and seen at work, on the one selected.
12. **The settings of the step.** Press Settings in the step bar. Every setting of the step in one window: the spike detection, the regions and the preprocessing, each read only here.
13. **How a setting works.** Press How it works on Excluded electrodes. Three texts: what it does, what it works with, what it changes.
14. **Close the settings.** Close the settings. Close the window.
15. **The Processing layout.** Open the Processing layout opens the layout where the recording is processed. It is a separate screen with its own tutorials.
16. **How preprocessing works.** How preprocessing works opens the explanation of each stage of the preprocessing, a separate screen. That window draws the path from spikes to windows, stage by stage.

In more detail: The Processing step replaces the Recording, Regions and Preprocessing steps: the recording, its electrodes and regions, and its preprocessing are set in one layout, the Processing layout, where the data are always shown and the results of the preprocessing and of the analysis are drawn on them. The step's settings window lists the spike detection (method, peak sign, threshold, peak isolation window), the regions (excluded electrodes, rate threshold, electrodes per region) and the preprocessing (bin width, smoothing width, window length), read only. The synthetic project's windows are x[s] = R~[s] / N: the population count per bin of 1 / f_s (f_s = 100 Hz), smoothed by a Gaussian of sd 40 ms and divided by N = 100 neurons; a window is 180 s, 18,000 bins.

## Tour 4: Simulation

The sources of the simulations and the simulated data of the full pipeline, with the synthetic project's numbers. About 2 minutes.

1. **Open the Simulation step.** Switches to the workflow Full pipeline, with training, and opens Simulation, with no source of simulations yet.
2. **The simulated data.** The networks learn from simulated data: 40,000 windows simulated from 20,000 parameter vectors in the synthetic project. Each parameter vector is drawn uniformly on the box of the 10 parameters and simulated in 2 wells, one 180-s window each.
3. **Add the simulations.** Press Add a source and choose a folder of simulations. Do it for me adds the first one. The simulations are a list of labelled sources too: the tool lists them and reads them on demand.
4. **The same settings for all.** All sources are processed with the same settings. A second bank is added the same way; its label names it.

In more detail: Arm S has 20,000 parameter vectors, two realisations each (the wells), one window per well: 40,000 windows. The search and the training that learn from them are the architecture step's (the GP's search and the Training information): there is no step of their own.

## Tour 5: The model's architecture

The drawing of the encoder and the flow, read only; the search's ranges, read only; the explanations in the settings; the routes to the model builder for a set-up and for a loaded model. About 5 minutes.

1. **Open the Architecture step.** Opens Architecture in the workflow Full pipeline, with training, at the top of the drawing.
2. **The joint model.** Two networks trained together: the encoder turns a window into a few numbers, the flow turns them into a distribution over the parameters. A window of the synthetic project is 18,000 bins; the encoder reduces it to the embedding z, and the flow gives the posterior given z.
3. **The search's ranges.** Where the networks are searched and trained, the left column shows the search's ranges: Encoder, Flow, Training. Nothing can be changed here. Each line gives the name, the range from its minimum to its maximum, and its unit or scale. They are the synthetic project's: its overrides on the code's default ranges for ten parameters.
4. **A range's explanation.** Click Learning rate in the left column. Its explanation opens under the drawing; the range itself is not changed.
5. **The expert level.** Open Settings at the top right, choose Expert under Layer, then close the menu. The level of detail changes which panels each step shows and how much each explanation says.
6. **The loss terms.** At the expert layer the column adds the ranges of the training's two loss terms. The metric term is searched by A2 only and the replicate term by A5 only.
7. **The GP's search.** Under the drawing: the GP's budget, 20 trials at random, then 4 rounds of 10. At the expert layer also the trials at once, the time limit, the seeds and the tuner's anchors.
8. **Training, computed.** Point at Trials per search: its formula appears under the two blocks. Trials per search, searches, trials in all, members, final trainings, epochs, patience and batch size, all from the configuration.
9. **Go inside the encoder.** Click Encoder in the drawing. The encoder opens into its stem, its stages and its head.
10. **Inside a stage.** Click Stage 1. The first block of the stage, layer by layer, with its shortcut.
11. **The explanation of a part.** Below the drawing: what the part is, what it is in this model and why it is there. Click any part to read about it; the title always names the part.
12. **Hide the explanations.** Open Settings, turn Explanations off, then close the menu. The texts go; the drawing, its numbers and the part's title stay.
13. **Show them again.** Open Settings and turn Explanations on again. The texts of the selected part return.
14. **Back to the whole model.** Click Model in the path above the drawing. The path shows where you are; each name takes you back to it.
15. **Setting up a training.** In a workflow that sets up a training, this button opens the model builder, where the search's space is set. The model builder is a separate screen: there the ranges of the search are set, with a slider of two heads for each.
16. **A loaded model.** Press Do it for me: the workflow becomes Diagnose a model and Architecture opens. In a workflow that loads a model file, this layout draws that model and shows its values, not ranges.
17. **Inspected, not changed.** A loaded model can be inspected, not changed. To explore it fully, open the model builder (expert). The line above the button says so; the button opens the full, explorable model builder.

In more detail: The joint model is q_omega(theta | h_psi(x)): a 1-D residual convolutional encoder h_psi and a neural spline flow q_omega trained together. The layout is read only in every layer and workflow. Where the architecture is searched and trained, its left column shows the search's ranges, computed by the model builder's own space (default_joint_space for the shape p = d_theta = 10 and the E anchor 64, then the synthetic project's overrides: depth 3 to 5, embedding 16 to 64, both poolings); the expert and author layers add the loss terms' ranges (searched only by the arm that has the term). Under the drawing, "The GP's search" gives the budget (20 initial trials, then 4 rounds of 10; from the expert layer also the trials at once, the time limit, the seeds, the noise and the tuner's anchors) and "Training" the computed numbers: 60 trials per search, 5 searches, 300 trials in all, 5 members, 25 final trainings; epochs 20 per trial and 40 per member, patience 10, the batch size searched among 256, 512 and 1024. Each row names its configuration key; the steps per epoch are not shown, because the configuration has no key for the number of training rows. Where a model is loaded, it shows that model's values. Explanations, in the settings menu, hides the three texts of the selected part and keeps the drawing, its numbers and the part's title.

## Tour 6: Running on this computer

The two routes, and the three stages in their fixed order, each started by you and opened only by the one before, with their progress. About 5 minutes.

1. **Open the Run step.** Do it for me switches to the Synthetic tutorial data and opens the Run step of the full pipeline, with every panel closed.
2. **Two routes.** The search and the training run either here or on a cluster. On this computer the tool runs every stage and shows its progress; on a cluster it writes the project file for you to run there.
3. **Choose this computer.** Click On this computer. The three stages appear.
4. **Three stages in order.** First the smoke tests, then the dry runs, then the whole chain. A stage opens only when the one before has passed. The smoke tests check the installation; the dry runs show what would be done; the whole chain does it.
5. **Start the smoke tests.** Press Start next to Smoke tests. The progress appears below the stages.
6. **Wait for them to pass.** Wait until they have passed, or press Do it for me. Then the dry runs open.
7. **More detail.** Open Settings at the top right, choose Standard under Layer, then close the menu. The standard level shows the parts of each stage and their counts.
8. **Start the dry runs.** Press Start next to Dry runs. The dry run reads the project file and shows the plan.
9. **The parts of a stage.** The bar shows how far the stage is. Below it, the parts of the stage, the current one in bold, and the count.
10. **Wait for the dry runs.** Wait, or press Do it for me. Then the whole chain opens.
11. **Every number.** Open Settings at the top right, choose Expert under Layer, then close the menu. The expert level adds the log.
12. **Start the whole chain.** Press Start next to The whole chain. It builds the banks, runs the searches and fits the ensembles.
13. **The log.** Every part has its line. The lines count what each part has done.
14. **Wait for the end.** Wait, or press Do it for me. All three stages have passed.

In more detail: The order is fixed on both routes: smoke tests, dry runs, the whole chain. A dry run (today pipeline.py run --dry-run) prints the plan and the refusals -- the stage table, every job and command line it would submit, the cores -- and submits or trains nothing. With the synthetic project the whole chain is its graph: the simulated bank (20 shards), the two cohorts' banks, five searches of 60 trials and five best fits of 5 members. Running it on this computer through the tool is proposed: today the sequencer submits to a PBS cluster only, and the prototype simulates the progress.

## Tour 7: Running on a cluster

The folders on the cluster, the environments, the submission settings and their rule, the project file, its copy, and the three stages to run there. About 6 minutes.

1. **Open the Run step.** Do it for me switches to the Synthetic tutorial data and opens the Run step of the full pipeline, with every panel closed.
2. **Choose a cluster.** Click On a cluster. A server or HPC where the package is installed in a Python environment.
3. **The folders on the cluster.** Where the simulations, the recordings and the work folders are on the cluster. Under each, the key of the project file it is written as.
4. **What this folder is.** Press the i next to Folder of the recordings. Every setting has an i that opens its explanation, at your level of detail.
5. **The explanation.** The panel on the right explains the folder of the recordings in plain words. At the standard level it also says what the setting works together with, what it changes and its typical values.
6. **Close the explanation.** Close the panel. The panel closes; the setting keeps its value.
7. **The submission settings.** How many cores the project may use, and what each job asks for. Cores in total, the sequencer's cores, cores, memory, wall time and queue of a trial, trials at once, resubmissions, the search's time limit, the cores of a best-fit member.
8. **Too few cores.** Press Do it for me to set the cores in total to 10. The settings now break a rule, and the tool says which.
9. **The rule.** The cores in total must hold the sequencer's job and the largest single job. With a sequencer of 4 cores and trials of 8, 10 cores cannot hold both; the file cannot be copied and the stages stay locked.
10. **Back to the project's value.** Press Do it for me to restore 120 cores. The problem disappears.
11. **What the cores in total are.** Press the i next to Cores in total. Every setting has an i that opens its explanation, at your level of detail.
12. **The explanation.** The panel on the right explains the cores in total in plain words. At the standard level it also says what the setting works together with, what it changes and its typical values.
13. **Close the explanation.** Close the panel. The panel closes; the setting keeps its value.
14. **The project file.** This is the part of the project file the step writes. It uses the pipeline's own configuration keys.
15. **Copy it.** Press Copy and paste the file on the cluster. Copy is disabled while a setting breaks the rule.
16. **Then, on the cluster.** Three things to run there, in this order. Mark each one when it has passed; the next one opens.
17. **The smoke tests passed.** Mark the smoke tests as passed. The dry run opens.
18. **The dry run passed.** Mark the dry run as passed. The whole chain opens.
19. **The whole chain.** Mark the whole chain when it has run. Its progress is followed on the cluster.
20. **One call, proposed.** In the future one call will start everything. python -m sbitool run <project>.json, or sbitool.run("<project>.json") from Python.

In more detail: The block uses the pipeline's configuration keys (config.py SCHEMA): paths.*, envs.*, search.trial.*, search.max_concurrent_trials, search.max_total_walltime_h, best_fit.*, driver.*, resources.max_cores, and for the synthetic kind synthetic.bank_job.ncpus. The rule is the one config.validate applies: resources.max_cores must be at least driver.ncpus plus the largest of search.trial.ncpus, best_fit.ncpus and the bank job's cores (for recordings: sim.ncpus and bank.verify.ncpus as well); with a list of searches, each search's own cap must hold its largest job and fit in max_cores less driver.ncpus. Today the three stages are the smoke tests (separate files), pipeline.py run --dry-run and pipeline.py submit; the single call python -m sbitool run <project>.json is proposed.

## Tour 8: Results

The model file, and the results' three layouts: the network diagnostics, the posteriors, the embeddings. About 3 minutes.

1. **Open the Results step.** Opens Results in Infer from a recording, the recording processed, no model file.
2. **Choose the model file.** Click the card to choose the model file. A model file is one bundle: the trained networks, their card and their checks. In the full pipeline the networks come from the Run step instead.
3. **Network diagnostics.** The diagnostics of the encoder and of the NPE need only the networks: its layout can be opened now. Its own layout, a separate screen.
4. **Posteriors.** The posteriors need the networks and a processed recording. The inference's span and draws are set in their layout. Its own layout, a separate screen.
5. **Embeddings.** Where the recording's windows fall in the encoder's embedding: the same needs as the posteriors. Its own layout, a separate screen.
6. **Without a recording.** Press Do it for me: the workflow becomes Diagnose a model, which has no Processing step. The diagnostics stay open; the posteriors and the embeddings are blocked and say what they wait for.
7. **Go to the summary.** Press Next: the summary comes after the results. Summary is the last step of every workflow that has results.
8. **Everything on one page.** The batches, the contents and what is saved, on one page. It is ready once the networks are there.

In more detail: The Results step replaces the Model, Inference and Posterior steps. Its three substeps each open a layout of their own: the network diagnostics (Diagnostics.dc.html), which need only the networks; the posteriors (Posteriors.dc.html) and the embeddings (Embeddings.dc.html), which also need a recording processed into its smoothed trace by the Processing step. The networks are there once the Run step's whole chain has trained them, or once a model file is chosen in this step. The inference's own settings (the span, the draws, the run) are the Posteriors layout's.

## Tour 9: Summary and saving

Which batches, how they are shown, which contents, and the export sets with what each will write. About 3 minutes.

1. **Open the Summary.** Opens Summary in Infer from a recording, with the project's batches and one export set.
2. **Which batches.** All the batches, or some by their labels. Do it for me leaves one out. The labels are the sources' labels.
3. **How they are shown.** Pooled, side by side by label, or both. Do it for me chooses both. Pooled shows the batches together as one.
4. **Which contents.** One row per kind of result the project holds. A kind not computed yet is shown faded and cannot be chosen.
5. **Save.** Under Save, one or more named export sets. Add an export set makes a new one; each has its own tab.
6. **An export set.** Its name, its batches, its contents and the format of each kind of file. Figures in PNG, SVG or PDF; tables in CSV or Parquet; arrays in NPZ or HDF5. With the configuration and the project file, or not.
7. **Where it is written.** By default in the project's folder, under exports and the set's name. Do it for me chooses Elsewhere. Elsewhere is the one case in which the tool writes outside the project's folder, and it says so.
8. **What it will write.** Before anything is saved, the set shows what it will write. The labels are folders; pooled results have their own folder.

In more detail: The Summary chooses the batches (summary.batches), how they are shown -- pooled, side by side, or both (summary.show) -- and the contents (summary.contents). Each export set (export.sets[]) has a name, batches, contents, a format per kind of file (figures PNG, SVG or PDF; tables CSV or Parquet; arrays NPZ or HDF5), the configuration and the project file or not, and a destination: exports/<set name>/ in the project's folder, or a path given by the user, the one case in which the tool writes outside the project's folder. Every key here is proposed: the pipeline reads none of them yet.

## Tour 10: Settings

The settings menu: the layer, the explanations, the motion and the palette, then the data shown and the opening logo. About 3 minutes.

1. **Start.** Starts from the flowchart of Infer from a recording, at the guided layer.
2. **Open the settings.** Press Settings at the top right. The current layer's name is written beside it. One menu holds what every layout shares: the layer, the explanations, the motion and the palette.
3. **Layer.** Choose Standard. Guided: the essentials. Standard: each window. Expert: every number. Author: building a model.
4. **Explanations.** Turn Explanations off. With it off, the running texts go; labels, values and units stay, and every i still opens its explanation.
5. **Explanations on.** Turn Explanations on again. On is the default here.
6. **Motion.** Turn Motion off. With it off nothing moves: no transition, no playback, and the opening logo stands still.
7. **Motion on.** Turn Motion on again. The page moves again.
8. **Palette.** Choose another palette. Two light palettes, Forest and Teal, and two dark ones, Rose and Olive.
9. **The data shown.** The screens can show the illustrative example or the Synthetic tutorial data. The tutorials use the second. In the illustrative example every name and number is a placeholder; the Synthetic tutorial data sets every value the synthetic project fixes and labels the rest as illustrative.
10. **The opening logo.** Play the opening logo again shows the first page once more. The logo takes, in turn, the forms of the analysis: the probe, its spikes, the encoder and the flow, the posterior; then it returns to the probe.
11. **Close the settings.** Press Settings again, or Escape, or click outside the menu. The focus returns to the gear.

In more detail: The settings menu is common to every layout: Layer, Explanations, Motion and Palette, in this order. The layer sets which panels each step shows, how much each explanation says and which text of each tutorial step is shown. The workflows, chosen on the page, have 3, 6, 3 and 1 steps; they are chosen in the workflows' menu of the top bar, with the layouts the page leads to. The data source switches every value the synthetic project fixes.

## Tour 11: Layouts

The layouts editor: what each step shows and in which order. About 4 minutes.

1. **Start.** Opens the settings menu at the whole flow, with every layout at its preset.
2. **Open the layouts.** Press Edit the layouts. The editor covers the screen.
3. **Choose a step.** Choose Run on the left. Each step says whether its layout is the preset or yours.
4. **Add an element.** Click Progress of the job on the right, or drag it into the middle. The right column lists what this step can show, each with a preview.
5. **Move it up.** Press the arrow on Progress of the job to move it up. You can also drag a card onto another to place it before it.
6. **Remove it.** Press the minus on Progress of the job. Removing an element only hides it in this step.
7. **Back to the preset.** Press Back to the preset. The step returns to the layout of your level of detail.
8. **Done.** Press Done. The editor closes.

In more detail: A layout is kept per step of the workflow; an element added by a click goes last; dragging a card onto another places it before it. Changing the layer resets every layout to the preset of that layer.
