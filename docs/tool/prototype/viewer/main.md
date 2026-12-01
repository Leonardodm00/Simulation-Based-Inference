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
3. **The flowchart.** The analysis is a chain of steps, from the recording to the posterior. This workflow has 5 steps. Each circle is a step with its own window; the workflow, chosen in the workflows' menu at the top, decides which steps appear and in which order.
4. **The state of each step.** The small mark on each circle says where the step stands: a tick when it is done, an exclamation mark when it needs you, a padlock when another step must come first, a dashed ring when it has not started. The marks differ by their shape, not only by their colour. The states here are an example project's, and they follow what you do: name a folder, run the stages, run the inference.
5. **Its substeps.** Point at Model (or move the focus to it with the Tab key): the circle grows a little and a dot appears on its outline for each of its substeps, listed by name above it; the step's reason appears under the flowchart. Each dot uses the same marks as the steps. Here the model file is chosen and its calibration is there, but its card has fields left to fill: the card needs attention, so the step does.
6. **The workflows' menu.** Press the workflow's name at the top left: the menu of the workflows opens. It lists every workflow with its number of steps, then the layouts this page leads to.
7. **Where the page leads.** The layouts this page opens: the Processing layout, the model builder and the explanation of preprocessing. The others are marked not built yet. Posterior results, embeddings, and the diagnostics of the encoder and of the NPE are planned layouts: they are named here and open nothing yet.
8. **The workflows.** Choose Full pipeline, with training. A workflow is a chain of steps, as long as the analysis needs: from 1 step to 9.
9. **Open the first step.** Click the first circle, Processing. Opening a step condenses the flowchart into a row of dots at the top, so the step's window has the room. Each dot keeps its state's mark.
10. **The step bar.** The bar shows where you are, a Settings button when the step has settings, and Back and Next. The dots after the current step are faded. Settings opens the settings of this step; Back and Next move along the workflow.
11. **Go to the next step.** Press Next. Next opens the following step of the workflow: here, Simulation.
12. **Back to the whole flow.** Press the button at the left of the dots to see the whole flowchart again. The whole flow returns with its labels and descriptions.
13. **The project file.** Press Project file at the top. It shows what the analysis has set so far. One file describes the whole project: the data, the preprocessing, the architecture and search, the training, and where it runs.
14. **Parts set and open.** The parts the example project has set, and those still open until a step writes them. In a workflow that loads a model file, the preprocessing, the architecture and the training come from that file.
15. **If you have a project file.** If you already have a project file, turn this switch on: every part is then read from it. Loading a file is offered, never required; without one, each step writes its part.
16. **Close the panel.** Close the panel. It opens from every step.
17. **Open the list of tutorials.** Tutorials, at the top, lists every tutorial of this screen. Open it. Each tutorial says what it covers, how long it takes and how many steps it has. Pick one to start it.
18. **The list of tutorials.** Pick a tutorial to start it. Each one starts by loading what it needs. Each entry gives its title, what it covers, the minutes and the number of steps. The texts follow your layer.

In more detail: The data source is a state of the viewer (`src`): with the synthetic tutorial data every value the synthetic project fixes is the project's own, read from its configuration (synth.json), its recorded-path evaluation (synth_rec_eval.json) and the bench generator's axis table when the frame is generated. The simulated arm draws theta uniformly on (0, 1)^10 with two wells per theta; each cohort has 3 conditions x 9 donors x 2 wells x 6 windows, one theta per donor drawn from its condition's distribution, recorded with the bank but withheld from training; R3 adds a range shift of the free axes, a drift and a contamination at gap severity pi = 0.3. The states of the steps are an example project's (illustrative): Processing is done when the folder of the recordings is named, Simulation when the folder of the simulations is, Run when its three stages have passed; Training is blocked by Run until then, Model by Training, Inference by Model or Processing, Posterior and Summary by Inference until the inference has run.

## Tour 2: The Processing step

The folder of the recordings, one recording at a time, the settings of the step, and the Processing layout it opens. About 3 minutes.

1. **Open the Processing step.** Opens Processing in Infer from a recording, at the guided layer, with the folder of the recordings not yet named.
2. **One step for the recording.** The recording, its regions and its preprocessing are one step. Its work is done in the Processing layout. The Processing layout shows the data -- voltage traces, raster, probe -- and draws the spikes, the bursts, the regions and the windows on them.
3. **Name the folder of the recordings.** Click the card to name the folder of the recordings. Recordings are given as a folder: the tool lists what it holds and reads a recording on demand, never the whole folder.
4. **What the tool lists.** The tool lists what it finds in the folder. The listing here is illustrative: the synthetic project's folder layout, as its bank builder writes it.
5. **What this folder is.** Press the i under the card. Every value and input has its explanation, at the detail of your layer.
6. **The explanation.** What the folder is, at the guided layer. More layers add what it works with, what it changes and typical values.
7. **Close the explanation.** Close it. Close the panel.
8. **Select a recording.** Select the second recording. One recording at a time: settings are set, and seen at work, on the one selected.
9. **The settings of the step.** Press Settings in the step bar. Every setting of the step in one window: the spike detection, the regions and the preprocessing, each read only here.
10. **How a setting works.** Press How it works on Excluded electrodes. Three texts: what it does, what it works with, what it changes.
11. **Close the settings.** Close the settings. Close the window.
12. **The Processing layout.** Open the Processing layout opens the layout where the recording is processed. It is a separate screen with its own tutorials.
13. **How preprocessing works.** How preprocessing works opens the explanation of each stage of the preprocessing, a separate screen. That window draws the path from spikes to windows, stage by stage.

In more detail: The Processing step replaces the Recording, Regions and Preprocessing steps: the recording, its electrodes and regions, and its preprocessing are set in one layout, the Processing layout, where the data are always shown and the results of the preprocessing and of the analysis are drawn on them. The step's settings window lists the spike detection (method, peak sign, threshold, peak isolation window), the regions (excluded electrodes, rate threshold, electrodes per region) and the preprocessing (bin width, smoothing width, window length), read only. The synthetic project's windows are x[s] = R~[s] / N: the population count per bin of 1 / f_s (f_s = 100 Hz), smoothed by a Gaussian of sd 40 ms and divided by N = 100 neurons; a window is 180 s, 18,000 bins.

## Tour 3: The raster of the Inference step

Choosing the span the inference reads, zooming, and playing the activity at different speeds. About 4 minutes.

1. **Open the raster.** Opens Inference with no span, the whole 60 s of the illustrative recording in view and normal speed.
2. **An illustrative signal.** The synthetic project has no probe and no spikes: this raster is the viewer's own drawing. Its windows are simulated directly, one pooled trace per well.
3. **Choose a span.** Drag across the raster to choose a span of time. The span sets which part of a recording is cut into windows. A click without dragging moves the cursor.
4. **Zoom to the span.** Press the button with four corners to zoom to the span. Zoom in and out halve or double the view around the span; the four corners fit the span; the arrows show the whole recording.
5. **Play the activity.** Press Play. The cursor runs through the span. Playback loops over the span. With Motion off in the settings, nothing plays.
6. **Change the speed.** Press the double arrows to play faster or slower. The speed goes from a quarter to four times real time.
7. **Pause.** Press Pause. The cursor stays where it stopped.
8. **Show the whole recording.** Press the double-headed arrow to see the whole recording again. The view returns to 0 to 60 s; the span is kept.
9. **Zooming with the wheel.** Turn the mouse wheel over the raster to zoom in and out around the moment under the pointer; double-click to see the whole recording. Shift with the wheel, or a sideways wheel, moves the window along the recording; the zoom buttons stay in step with the wheel.
10. **The Processing layout.** Open the Processing layout shows the recording with its probe and its traces. There the spikes, the bursts and the windows are drawn on the data.

In more detail: A drag shorter than 0.3 s is a click that moves the cursor. Zoom in stops at a view of 2 s; playback advances the cursor by 0.06 s times the speed every 60 ms and loops over the span. With the synthetic data the inference uses every window of the cohort, so the span applies to the illustrative raster only. With Motion off in the settings nothing plays.

## Tour 4: Simulation, search and training

The folder of the simulations, the simulation, the search and the training of the full pipeline, with the synthetic project's numbers. About 3 minutes.

1. **Open the Simulation step.** Switches to the workflow Full pipeline, with training, and opens Simulation, with no folder named yet.
2. **The simulated data.** The networks learn from simulated data: 40,000 windows simulated from 20,000 parameter vectors in the synthetic project. Each parameter vector is drawn uniformly on the box of the 10 parameters and simulated in 2 wells, one 180-s window each.
3. **Name the folder of the simulations.** Click the card to name the folder of the simulations. The simulations are a folder too: the tool lists them and reads them on demand.
4. **Training.** Click the dot Training. The best trial of each search is trained again, several times. The search itself is set in the model builder; its numbers are in the Architecture step.
5. **The final networks.** Each search's best trial becomes an ensemble of 5 networks. The ensemble's 5 networks share one split and differ by their seed.

In more detail: Arm S has 20,000 parameter vectors, two realisations each (the wells), one window per well: 40,000 windows. Each search is a Gaussian-process search of 60 trials (20 initial points, then 4 rounds of 10), each trial trained for 20 epochs; each search's best trial is refitted as an ensemble of 5 members (seeds 1 to 5, 40 epochs, patience 10).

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

## Tour 8: The model and its layers of detail

The model file, what the model is, its calibration, the layouts it leads to, and the expert and author panels. About 3 minutes.

1. **Open the Model step.** Opens Model with the Synthetic tutorial data, at the guided layer.
2. **Choose the model file.** Click the card to choose the model file. A model file is one bundle: the trained networks, their card and their checks.
3. **What the model is.** The model's question, what it infers, what it was trained on and what it reads. For the Synthetic tutorial data: the A2 ensemble of 5 networks, inferring the 10 burst parameters from 180-s windows of one pooled trace per well.
4. **Calibration.** How well the model's uncertainty matches the truth on held-out simulations. The figures shown are illustrative. Coverage of the 90% intervals, SBC and TARP, measured on simulations the networks did not train on.
5. **The other layouts.** Two buttons open the model builder and the explanation of preprocessing. The diagnostics of the encoder and of the NPE are not built yet. Each built layout has its own tutorials.
6. **The expert level.** Open Settings at the top right, choose Expert under Layer, then close the menu. The level of detail changes which panels each step shows and how much each explanation says.
7. **Expert details.** Every number behind the model: the networks, the sampling, the model file, the training and the search. Per network the gate and the draws; the sampling's seed and batch rows; the command that repeats the run.
8. **The author level.** Open Settings at the top right, choose Author under Layer, then close the menu. The author level is for someone preparing a model.
9. **Model preparation.** The project, the checks of the model file and its card, with the fields still to fill. The card is a draft until every field is filled.

In more detail: The calibration figures are coverage of the intervals, SBC and TARP on held-out simulations, as the evaluation computes them; in this prototype they are illustrative. The expert panel shows 5 networks of 200 draws each, seed 4242 and batch rows 64, the synthetic project's values; the per-network values are illustrative. The diagnostics of the encoder and of the NPE are layouts not built yet.

## Tour 9: Inference and its progress

The draws and the span with their explanations, running the inference and the progress display at three levels of detail. About 5 minutes.

1. **Open the Inference step.** Opens Inference with nothing run yet.
2. **What will be run.** With the Synthetic tutorial data every window of cohort R0 is used: 54 wells, 6 windows each, 324 windows. Each window gets 1,000 draws from the posterior: 200 from each of the 5 networks.
3. **How many draws.** Press the i next to Draws per window. Every setting has an i that opens its explanation, at your level of detail.
4. **The explanation.** The panel on the right explains the draws in plain words. At the standard level it also says what the setting works together with, what it changes and its typical values.
5. **Close the explanation.** Close the panel. The panel closes; the setting keeps its value.
6. **What the span is.** Press the i next to the span. Every setting has an i that opens its explanation, at your level of detail.
7. **The explanation.** The panel on the right explains the span in plain words. At the standard level it also says what the setting works together with, what it changes and its typical values.
8. **Close the explanation.** Close the panel. The panel closes; the setting keeps its value.
9. **Run.** Press Run. The progress appears under the button.
10. **Progress, essentials.** What is happening and about how long is left. The guided level shows one line and the time left.
11. **More detail.** Open Settings at the top right, choose Standard under Layer, then close the menu. Choose Standard.
12. **The four stages.** The run has four stages: cutting the windows, sampling, pooling and checking. The current stage is in bold, with how many windows or window-network pairs are done.
13. **Every number.** Open Settings at the top right, choose Expert under Layer, then close the menu. Choose Expert.
14. **The log.** The expert level adds the network being sampled, the speed and the windows flagged so far. The last line is the log line of the command.
15. **Wait for the end.** Wait until the progress says Done. The result appears in Posterior.

In more detail: Each window gets n_post = 1,000 draws, n_post / M = 200 from each of the M = 5 members: member k (k = 0 to M - 1) draws from seed + k, with seed 4242 and batch rows 64, the values of the synthetic project's recorded-path evaluation. Sampling is counted in window-network pairs: 324 x 5 for a synthetic cohort. The prototype's run lasts 9 s and computes nothing.

## Tour 10: The posterior and the summary

The pooled posterior, the windows flagged by the gate, the windows view and the summary page. About 4 minutes.

1. **Open the Posterior step.** Opens Posterior with a finished run.
2. **The pooled posterior.** One row per parameter: the bar is the 90% interval, the mark the median, the dots each window's median. For the Synthetic tutorial data the values are illustrative. Pooled over the windows: a description of them, not one estimate for the culture. The 10 rows are the synthetic project's parameters with their ranges.
3. **Windows flagged by the gate.** A flagged window looks unlike the simulations the model learned from. It is reported, with no verdict. The count here is illustrative. The gate compares each window's embedding with those of simulated windows; a window is flagged when its p-value is below 0.05. Cohort R3 was built with a deliberate gap from the simulator. Posterior results and Embeddings, below, are layouts not built yet.
4. **The coordinates.** Press Settings. The parameters can be shown in their units or on the 0 to 1 scale the networks work in.
5. **Close the settings.** Press the cross. Close the window.
6. **The windows view.** Open Settings at the top right, choose Standard under Layer, then close the menu. The standard level adds the windows one by one.
7. **One window at a time.** A timeline of the windows, one window's trace and its own posterior with its gate value. The drawing is illustrative: a synthetic window is 180 s of one well's pooled trace and its posterior has 10 marginals.
8. **The summary.** Press Next. The summary is the last step.
9. **Everything on one page.** The data, the model and its settings, and the pooled posterior, ready to export. For the Synthetic tutorial data: cohort R0, 324 windows, bins of 0.01 s, smoothing 0.04 s, 1,000 draws, seed 4242.

In more detail: The pooled posterior is the mixture over the windows, never called the recording's posterior. The gate: for each member m, t_m(x) is the squared MMD between the window's embedding and the reference embeddings of simulated windows; T(x) is the mean over the members of their ranks; p(x) is computed against null rows of simulated windows; the window is flagged when p(x) < 0.05. Posterior results and embeddings are layouts not built yet.

## Tour 11: Settings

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

In more detail: The settings menu is common to every layout: Layer, Explanations, Motion and Palette, in this order. The layer sets which panels each step shows, how much each explanation says and which text of each tutorial step is shown. The workflows, chosen on the page, have 5, 9, 3 and 1 steps; they are chosen in the workflows' menu of the top bar, with the layouts the page leads to. The data source switches every value the synthetic project fixes.

## Tour 12: Layouts

The layouts editor: what each step shows and in which order. About 4 minutes.

1. **Start.** Opens the settings menu at the whole flow, with every layout at its preset.
2. **Open the layouts.** Press Edit the layouts. The editor covers the screen.
3. **Choose a step.** Choose Posterior on the left. Each step says whether its layout is the preset or yours.
4. **Add an element.** Click Windows and posterior on the right, or drag it into the middle. The right column lists what this step can show, each with a preview.
5. **Move it up.** Press the arrow on Windows and posterior to move it up. You can also drag a card onto another to place it before it.
6. **Remove it.** Press the minus on Windows and posterior. Removing an element only hides it in this step.
7. **Back to the preset.** Press Back to the preset. The step returns to the layout of your level of detail.
8. **Done.** Press Done. The editor closes.

In more detail: A layout is kept per step of the workflow; an element added by a click goes last; dragging a card onto another places it before it. Changing the layer resets every layout to the preset of that layer.
