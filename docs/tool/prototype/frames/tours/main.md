# The viewer: tutorial

The viewer is the minimal screen of the application: it takes a user from what an analysis loads to the posterior, one step at a time. This page follows the same tours as the interactive tutorials (the Tutorials button at the top of the viewer), step for step, so it can be read without them.

## The data the tutorials run on

The Synthetic tutorial data: the synthetic project, whose windows are simulated by the bench burst generator (100 neurons per well, windows of 180 s at 100 Hz) from 10 parameters with known true values; two synthetic cohorts, R0 (no gap) and R3 (gap 0.3), stand in for recordings.

The synthetic project is a test with known answers. Its windows are simulated by the bench burst generator, so the true parameters behind every window are known: the simulated arm draws 20,000 parameter vectors uniformly on the box of the 10 parameters, two wells each, one window of 180 s per well (40,000 windows). Each cohort stands in for a recording: 3 conditions x 9 donors x 2 wells x 6 windows = 324 windows; its parameters are recorded with it and withheld from training, which is how the project's evaluation checks the posteriors. Cohort R3 was built with a deliberate gap from the simulator. A window flagged by the gate is one whose embedding looks unlike those of simulated windows (p below 0.05).

The synthetic project has no probe, no electrodes and no spike detection: the probe, the raster and the regions shown with it are the viewer's own illustrative signal, and so are the posterior values and the counts of flagged windows. The screens say so where it applies.

To follow a tour by hand, open the general settings and choose the synthetic tutorial data under Data. In the steps below, "Do it for me" in the interactive tour performs the step for you.

## Tour 1: Getting started

The tutorial data, the flowchart that condenses into dots, moving between steps, the project file and where the tutorials live. About 3 minutes.

1. **Load the tutorial data.** Do it for me switches the data source to the Synthetic tutorial data, the guided level, the workflow Infer from a recording and the whole flowchart.
2. **What the tutorial data are.** The synthetic project is a test with known answers: its windows are simulated, so the true parameters behind every window are known. Two synthetic cohorts stand in for recordings. The bench burst generator simulates 100 neurons per well and pools them into one trace; 10 parameters set its bursts. The simulated arm has 20,000 parameter vectors; cohorts R0 (no gap) and R3 (gap 0.3) have 324 windows each, and their true parameters are recorded but withheld from training.
3. **The flowchart.** The analysis is a chain of steps, from what you load to the posterior. This workflow has 8 steps. Each circle is a step with its own screen; the workflow, chosen in the general settings, decides which steps appear and in which order.
4. **Open the first step.** Click the first circle, Load. Opening a step condenses the flowchart into a row of dots at the top, so the step's screen has the room.
5. **The step bar.** The bar shows where you are, a Settings button when the step has settings, and Back and Next. The dots after the current step are faded. Settings opens the settings of this step; Back and Next move along the workflow.
6. **Go to the next step.** Press Next. Next opens the following step of the workflow: here, Recording.
7. **Back to the whole flow.** Press the button at the left of the dots to see the whole flowchart again. The whole flow returns with its labels and descriptions.
8. **The project file.** Press Project file at the top. It shows what the analysis has set so far. One file describes the whole project: the data, the preprocessing, the architecture and search, the training, and where it runs.
9. **Parts set and open.** Nothing is set yet: every part is open until a step writes it. In a workflow that loads a model file, the preprocessing, the architecture and the training come from that file.
10. **Close the panel.** Close the panel. It opens from every step.
11. **Open the list of tutorials.** Tutorials, at the top, lists every tutorial of this screen. Open it. Each tutorial says what it covers, how long it takes and how many steps it has. Pick one to start it.
12. **The list of tutorials.** Pick a tutorial to start it. Each one starts by loading what it needs. Each entry gives its title, what it covers, the minutes and the number of steps. The texts follow your level of detail.

In more detail: The data source is a state of the viewer (`src`): with the synthetic tutorial data every value the synthetic project fixes is the project's own, read from its configuration (synth.json), its recorded-path evaluation (synth_rec_eval.json) and the bench generator's axis table when the frame is generated. The simulated arm draws theta uniformly on (0, 1)^10 with two wells per theta; each cohort has 3 conditions x 9 donors x 2 wells x 6 windows, one theta per donor drawn from its condition's distribution, recorded with the bank but withheld from training; R3 adds a range shift of the free axes, a drift and a contamination at gap severity pi = 0.3.

## Tour 2: What the analysis starts from

Folders instead of files, what the tool lists in them, the optional project file and the project-file panel. About 4 minutes.

1. **Open the Load step.** Do it for me switches to the Synthetic tutorial data and opens the Load step, with every panel closed.
2. **The inputs.** This workflow needs a model file and the folder of your recordings. Recordings and simulations are given as folders, never loaded whole: the tool lists what a folder holds and reads it on demand.
3. **No project file needed.** You do not need a project file: the tool builds it as you go through the steps. If you already have one, the switch I already have a project file loads it and every part is set from it.
4. **Choose the model file.** Click the Model file card. With the Synthetic tutorial data the model stands for the A2 ensemble of the synthetic project.
5. **Name the folder of the recordings.** Click the card Folder of the recordings. The tool shows the folder and lists what it finds there.
6. **What the tool lists.** The synthetic cohorts stand in for recordings: R0 without a gap from the simulator, R3 with one. Each cohort is one shard of 324 windows in its own folder.
7. **What this folder is.** Press the i next to the folder. Every setting has an i that opens its explanation, at your level of detail.
8. **The explanation.** The panel on the right explains the folder of the recordings in plain words. At the standard level it also says what the setting works together with, what it changes and its typical values.
9. **Close the explanation.** Close the panel. The panel closes; the setting keeps its value.
10. **If you have a project file.** Turn on I already have a project file. The file then sets every part of the project.
11. **See the file grow.** Press Project file. Every part is now set from your file.
12. **Every part set.** All the parts are set. Without a file, each step would set its own part as you go.
13. **Close the panel.** Close the panel. It opens from every step.
14. **Other workflows, other inputs.** Other workflows start from other inputs. The full pipeline starts from the two folders, the simulations and the recordings; Diagnose a model from the model file alone.

In more detail: A model file is one bundle (manifest, card, the members' weights, the evaluation on the simulated data and the gate's sets); every file is checked by its digest when it is read. The simulations and the recordings are folders: the synthetic banks are written by the bank builder as <banks>/synth_sim (20 shards, shard_0000.npz to shard_0019.npz, each with its .json record, and BANK_RECORD.json) and <banks>/synth_real_R0 and synth_real_R3 (one shard each). Listing a folder inside the tool is proposed, not built. Without a project file each step writes its part of it; the panel lists the five parts: data, preprocessing, architecture and search, training, where it runs.

## Tour 3: The recording: the probe

The probe with a statistic per electrode, its colour scale and the selected electrode. About 3 minutes.

1. **Open the Recording step.** Opens the step Recording, with the firing rate shown and no electrode chosen.
2. **An illustrative signal.** The synthetic project has no probe and no electrodes: its windows are simulated directly. What you see here is the viewer's own drawing, so you can learn the screen. Each synthetic well is one pooled trace of 100 simulated neurons; there is no spike detection and no electrode to choose. The probe, the raster and the regions are illustrative and labelled so.
3. **Choose the statistic.** The probe colours each electrode by a number. Choose Regularity. Rate is the firing rate over the chosen span; Regularity is the coefficient of variation of the inter-spike intervals; Live shows the spikes of the last 0.3 s during playback.
4. **The colour scale.** Darker means a larger value. The scale ends at the largest value on the probe. The scale names the statistic and its largest value; an electrode with too few spikes shows none.
5. **Select an electrode.** Click any electrode other than the one selected. The selected electrode has a dark ring; its row is marked on the raster and its spikes appear below it.
6. **The selected electrode.** Below the probe: its rate, its number of spikes and, when it has one, its region. The values are over the span chosen on the raster, or the whole recording when none is chosen.
7. **Zooming the probe.** Turn the mouse wheel over the probe to zoom in on the electrodes under the pointer; Fit shows the whole probe again. The wheel zooms the probe around the pointer, from 1x to 4x; the electrodes stay selectable while zoomed.
8. **The data inspector.** Open the data inspector to look at any electrode closely: its traces, its statistics, whether it is excluded. The inspector shows the probe, the selected electrodes' traces and statistics, the exclusions and the thresholds.

In more detail: Rate is n / (t1 - t0) over the span; Regularity is the CV of the inter-spike intervals, shown with at least 4 spikes. In the synthetic project each window is the Gaussian-smoothed population count per bin divided by the 100 neurons (the per-unit mean), the analogue of a recording's per-electrode mean; there is no probe, so this panel is illustrative.

## Tour 4: The recording: the raster

Choosing a span, zooming, playing the activity at different speeds, and the single electrode. About 4 minutes.

1. **Open the raster.** Opens Recording with no span, the whole 60 s of the illustrative recording in view and normal speed.
2. **Choose a span.** Drag across the raster to choose a span of time. The span sets the statistics on the probe and, in Inference, which part of a recording is cut into windows. A click without dragging moves the cursor.
3. **Zoom to the span.** Press the button with four corners to zoom to the span. Zoom in and out halve or double the view around the span; the four corners fit the span; the arrows show the whole recording.
4. **Play the activity.** Press Play. The cursor runs through the span and the probe shows the spikes as they happen. Playback switches the probe to Live and loops over the span.
5. **Change the speed.** Press the double arrows to play faster or slower. The speed goes from a quarter to four times real time.
6. **Pause.** Press Pause. The cursor stays where it stopped.
7. **The single electrode.** Under the raster: the selected electrode's spikes and how many fall in each bin of the view. The bars count the spikes in 60 bins of the visible window.
8. **Show the whole recording.** Press the double-headed arrow to see the whole recording again. The view returns to 0 to 60 s; the span is kept.
9. **Zooming with the wheel.** Turn the mouse wheel over the raster or the single electrode to zoom in and out around the moment under the pointer; double-click to see the whole recording. Shift with the wheel, or a sideways wheel, moves the window along the recording; the zoom buttons stay in step with the wheel.

In more detail: A drag shorter than 0.3 s is a click that moves the cursor. Zoom in stops at a view of 2 s; playback advances the cursor by 0.06 s times the speed every 60 ms and loops over the span. With the synthetic data the inference uses every window of the cohort, so the span applies to the illustrative raster only.

## Tour 5: Regions, exclusions and the settings windows

The regions, excluding an electrode and its explanation, and the settings window of a step. About 4 minutes.

1. **Open the Regions step.** Opens Regions with the Synthetic tutorial data.
2. **The regions.** A region pools the spikes of neighbouring electrodes into one trace. The synthetic project has no counterpart: each of its wells is already one pooled trace. Each region has a centre, its electrodes and their mean rate; an excluded electrode enters no region. The table and its buttons are illustrative in this prototype.
3. **Regions on the probe.** On the probe the regions are the numbered frames. An electrode inside a region has a coloured ring.
4. **Exclude an electrode.** Press Exclude the selected electrode. The electrode is marked on the probe and enters no region.
5. **Why exclude.** Press the i next to Excluded electrodes. Every setting has an i that opens its explanation, at your level of detail.
6. **The explanation.** The panel on the right explains excluded electrodes in plain words. At the standard level it also says what the setting works together with, what it changes and its typical values.
7. **Close the explanation.** Close the panel. The panel closes; the setting keeps its value.
8. **Open the settings of this step.** Press Settings. Every step with settings has this window: each setting with its value and whether you may change it.
9. **How a setting works.** Press How it works next to Rate threshold. Each setting says what it does, what it works together with and what it changes.
10. **Close the settings.** Press the cross to close the window. Clicking outside the window closes it too.

In more detail: An excluded electrode is treated like an electrode below the rate threshold. A recording's regions are formed by the extractor's own rule, and a region's trace is its smoothed spike count per bin divided by its electrodes. The settings window gives, for each setting, its value, whether it is yours to change or fixed by the model, and three texts: what it does, what it works with, what it changes.

## Tour 6: Preprocessing

One recording at a time, the values of the preprocessing, their settings window and the preprocessing window. About 3 minutes.

1. **Open the Preprocessing step.** Opens Preprocessing with the Synthetic tutorial data.
2. **One configuration for both.** The spikes are counted in short bins and smoothed. The same settings are used for the simulated data and the recordings, so both look alike to the networks. In the synthetic project the bins are 10 ms (1 / 100 Hz) and the smoothing has a standard deviation of 40 ms; a window is 180 s, 18,000 bins.
3. **Select a recording.** Click the second recording: cohort R3. Among the recordings of the folder one is selected at a time.
4. **Why one recording.** Press the i next to the recordings. Every setting has an i that opens its explanation, at your level of detail.
5. **The explanation.** The panel on the right explains the selected recording in plain words. At the standard level it also says what the setting works together with, what it changes and its typical values.
6. **Close the explanation.** Close the panel. The panel closes; the setting keeps its value.
7. **The settings window.** Press Settings. Bin width, smoothing width and window length, each fixed by the model.
8. **Why they are locked.** Press How it works next to Bin width. The bin width must equal the one of the simulated data the networks learned from.
9. **Close the settings.** Press the cross. Close the window.
10. **The preprocessing workbench.** Open the preprocessing workbench to see each parameter at work on the selected recording. The workbench shows live views of the path, from raw data or spike trains to the windows.
11. **How preprocessing works.** How preprocessing works opens the window that explains each stage, from spikes to windows. That window draws the path from spikes to windows, stage by stage.

In more detail: The synthetic project's windows are x[s] = R~[s] / N: the population count per bin of 1 / f_s (f_s = 100 Hz), smoothed by a Gaussian of sd 40 ms and divided by N = 100 neurons; a window is 180 s, 18,000 bins. The bin width and the smoothing are fixed when a model is prepared, for the simulated data and the recordings alike.

## Tour 7: Simulation, search and training

The simulation, the search and the training of the full pipeline, with the synthetic project's numbers. About 3 minutes.

1. **Open the Simulation step.** Switches to the workflow Full pipeline, with training, and opens Simulation.
2. **The simulated data.** The networks learn from simulated data: 40,000 windows simulated from 20,000 parameter vectors in the synthetic project. Each parameter vector is drawn uniformly on the box of the 10 parameters and simulated in 2 wells, one 180-s window each.
3. **The search.** Click the dot Optimisation. The search tries settings of the networks and keeps the best.
4. **Trials of the search.** Each search tries 60 settings of the networks. 60 trials per search: 20 initial points, then 4 rounds of 10. The synthetic project runs 5 searches: A1 once, A2 and A5 with each cohort.
5. **Training.** Click the dot Training. The best trial of each search is trained again, several times.
6. **The final networks and the arms.** Each search's best trial becomes an ensemble of 5 networks. The button opens a window that compares the three arms. The ensemble's 5 networks share one split and differ by their seed; the arms A1, A2 and A5 differ by the terms of the loss.

In more detail: Arm S has 20,000 parameter vectors, two realisations each (the wells), one window per well: 40,000 windows. Each search is a Gaussian-process search of 60 trials (20 initial points, then 4 rounds of 10), each trial trained for 20 epochs; each search's best trial is refitted as an ensemble of 5 members (seeds 1 to 5, 40 epochs, patience 10).

## Tour 8: The model's architecture

The drawing of the encoder and the flow, read only; the explanations switch; the routes to the model builder for a set-up and for a loaded model. About 5 minutes.

1. **Open the Architecture step.** Opens Architecture in the workflow Full pipeline, with training, at the top of the drawing.
2. **The joint model.** Two networks trained together: the encoder turns a window into a few numbers, the flow turns them into a distribution over the parameters. A window of the synthetic project is 18,000 bins; the encoder reduces it to the embedding z, and the flow gives the posterior given z.
3. **The values, read only.** The values of the model drawn. Nothing can be changed here. Depth, widths, embedding size, head and flow: the drawing is built from them. They are illustrative for the Synthetic tutorial data, whose networks were chosen by its search.
4. **Go inside the encoder.** Click Encoder in the drawing. The encoder opens into its stem, its stages and its head.
5. **Inside a stage.** Click Stage 1. The first block of the stage, layer by layer, with its shortcut.
6. **The explanation of a part.** Below the drawing: what the part is, what it is in this model and why it is there. Click any part to read about it; the title always names the part.
7. **Hide the explanations.** Turn the switch Explanations off. The texts go; the drawing, its numbers and the part's title stay.
8. **Show them again.** Turn the switch on again. The texts of the selected part return.
9. **Back to the whole model.** Click Model in the path above the drawing. The path shows where you are; each name takes you back to it.
10. **Setting up a training.** In a workflow that sets up a training, this button opens the model builder, where the search's space is set. The model builder is a separate screen: there the space of the search is set, and the higher levels of detail open more of it.
11. **The three arms.** Compare the three arms opens the window that shows what each loss term adds. A1 is the NPE term alone, A2 adds the metric term on the recordings, A5 the replicate term.
12. **A loaded model.** Open the general settings, choose the workflow Diagnose a model, close them, then click Architecture. In a workflow that loads a model file, this layout draws that model.
13. **Inspected, not changed.** A loaded model can be inspected, not changed. To explore it fully, open the model builder (expert). The line above the button says so; the button opens the full, explorable model builder.

In more detail: The joint model is q_omega(theta | h_psi(x)): a 1-D residual convolutional encoder h_psi and a neural spline flow q_omega trained together. The layout is read only in every layer and workflow: in a workflow that loads a model file it draws that model, and in the full pipeline it sends the user to the model builder to tune the search. The Explanations switch hides the three texts of the selected part and keeps the drawing, its numbers and the part's title.

## Tour 9: Running on this computer

The two routes, and the three stages in their fixed order, each started by you and opened only by the one before, with their progress. About 5 minutes.

1. **Open the Run step.** Do it for me switches to the Synthetic tutorial data and opens the Run step of the full pipeline, with every panel closed.
2. **Two routes.** The search and the training run either here or on a cluster. On this computer the tool runs every stage and shows its progress; on a cluster it writes the project file for you to run there.
3. **Choose this computer.** Click On this computer. The three stages appear.
4. **Three stages in order.** First the smoke tests, then the dry runs, then the whole chain. A stage opens only when the one before has passed. The smoke tests check the installation; the dry runs show what would be done; the whole chain does it.
5. **Start the smoke tests.** Press Start next to Smoke tests. The progress appears below the stages.
6. **Wait for them to pass.** Wait until they have passed, or press Do it for me. Then the dry runs open.
7. **More detail.** Do it for me switches to the standard level. The standard level shows the parts of each stage and their counts.
8. **Start the dry runs.** Press Start next to Dry runs. The dry run reads the project file and shows the plan.
9. **The parts of a stage.** The bar shows how far the stage is. Below it, the parts of the stage, the current one in bold, and the count.
10. **Wait for the dry runs.** Wait, or press Do it for me. Then the whole chain opens.
11. **Every number.** Do it for me switches to the expert level. The expert level adds the log.
12. **Start the whole chain.** Press Start next to The whole chain. It builds the banks, runs the searches and fits the ensembles.
13. **The log.** Every part has its line. The lines count what each part has done.
14. **Wait for the end.** Wait, or press Do it for me. All three stages have passed.

In more detail: The order is fixed on both routes: smoke tests, dry runs, the whole chain. A dry run (today pipeline.py run --dry-run) prints the plan and the refusals -- the stage table, every job and command line it would submit, the cores -- and submits or trains nothing. With the synthetic project the whole chain is its graph: the simulated bank (20 shards), the two cohorts' banks, five searches of 60 trials and five best fits of 5 members. Running it on this computer through the tool is proposed: today the sequencer submits to a PBS cluster only, and the prototype simulates the progress.

## Tour 10: Running on a cluster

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

## Tour 11: The model and its layers of detail

What the model is, its calibration, the links to the other windows, and the expert and author panels. About 3 minutes.

1. **Open the Model step.** Opens Model with the Synthetic tutorial data, at the guided level.
2. **What the model is.** The model's question, what it infers, what it was trained on and what it reads. For the Synthetic tutorial data: the A2 ensemble of 5 networks, inferring the 10 burst parameters from 180-s windows of one pooled trace per well.
3. **Calibration.** How well the model's uncertainty matches the truth on held-out simulations. The figures shown are illustrative. Coverage of the 90% intervals, SBC and TARP, measured on simulations the networks did not train on.
4. **The other windows.** Three buttons open the model builder, the comparison of the arms and the preprocessing window. They open separate screens. Each window has its own tutorials.
5. **The expert level.** Open the general settings, choose Expert under Level of detail, then close them. The level of detail changes which panels each step shows and how much each explanation says.
6. **Expert details.** Every number behind the model: the networks, the sampling, the model file, the training and the search. Per network the gate and the draws; the sampling's seed and batch rows; the command that repeats the run.
7. **The author level.** Open the general settings, choose Author, then close them. The author level is for someone preparing a model.
8. **Model preparation.** The project, the checks of the model file and its card, with the fields still to fill. The card is a draft until every field is filled.

In more detail: The calibration figures are coverage of the intervals, SBC and TARP on held-out simulations, as the evaluation computes them; in this prototype they are illustrative. The expert panel shows 5 networks of 200 draws each, seed 4242 and batch rows 64, the synthetic project's values; the per-network numbers are illustrative.

## Tour 12: Inference and its progress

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
11. **More detail.** Open the general settings, choose Standard, then close them. Choose Standard.
12. **The four stages.** The run has four stages: cutting the windows, sampling, pooling and checking. The current stage is in bold, with how many windows or window-network pairs are done.
13. **Every number.** Open the general settings, choose Expert, then close them. Choose Expert.
14. **The log.** The expert level adds the network being sampled, the speed and the windows flagged so far. The last line is the log line of the command.
15. **Wait for the end.** Wait until the progress says Done. The result appears in Posterior.

In more detail: Each window gets n_post = 1,000 draws, n_post / M = 200 from each of the M = 5 members: member k (k = 0 to M - 1) draws from seed + k, with seed 4242 and batch rows 64, the values of the synthetic project's recorded-path evaluation. Sampling is counted in window-network pairs: 324 x 5 for a synthetic cohort. The prototype's run lasts 9 s and computes nothing.

## Tour 13: The posterior and the summary

The pooled posterior, the windows flagged by the gate, the windows view and the summary page. About 4 minutes.

1. **Open the Posterior step.** Opens Posterior with a finished run.
2. **The pooled posterior.** One row per parameter: the bar is the 90% interval, the mark the median, the dots each window's median. For the Synthetic tutorial data the values are illustrative. Pooled over the windows: a description of them, not one estimate for the culture. The 10 rows are the synthetic project's parameters with their ranges.
3. **Windows flagged by the gate.** A flagged window looks unlike the simulations the model learned from. It is reported, with no verdict. The count here is illustrative. The gate compares each window's embedding with those of simulated windows; a window is flagged when its p-value is below 0.05. Cohort R3 was built with a deliberate gap from the simulator.
4. **The coordinates.** Press Settings. The parameters can be shown in their units or on the 0 to 1 scale the networks work in.
5. **Close the settings.** Press the cross. Close the window.
6. **The windows view.** Open the general settings, choose Standard, then close them. The standard level adds the windows one by one.
7. **One window at a time.** A timeline of the windows, one window's trace and its own posterior with its gate value. The drawing is illustrative: a synthetic window is 180 s of one well's pooled trace and its posterior has 10 marginals.
8. **The summary.** Press Next. The summary is the last step.
9. **Everything on one page.** The data, the model and its settings, and the pooled posterior, ready to export. For the Synthetic tutorial data: cohort R0, 324 windows, bins of 0.01 s, smoothing 0.04 s, 1,000 draws, seed 4242.

In more detail: The pooled posterior is the mixture over the windows, never called the recording's posterior. The gate: for each member m, t_m(x) is the squared MMD between the window's embedding and the reference embeddings of simulated windows; T(x) is the mean over the members of their ranks; p(x) is computed against null rows of simulated windows; the window is flagged when p(x) < 0.05.

## Tour 14: General settings

Palettes, the four levels of detail, the workflows and the data source. About 3 minutes.

1. **Start.** Starts from the flowchart of Infer from a recording, at the guided level.
2. **Open the general settings.** Press the settings button at the top right. The general settings slide in from the right.
3. **Palette.** Choose another palette. Two light palettes, Forest and Teal, and two dark ones, Rose and Olive.
4. **The opening logo.** Play the opening logo again shows the first page once more. The logo takes, in turn, the forms of the analysis: the probe, its spikes, the encoder and the flow, the posterior; then it returns to the probe.
5. **Level of detail.** Choose Standard. Guided: the essentials. Standard: each window. Expert: every number. Author: building a model.
6. **Workflow.** Choose Full pipeline, with training. A workflow is a chain of steps, as long as the analysis needs: from 4 steps to 12.
7. **The data shown.** The screens can show the illustrative example or the Synthetic tutorial data. The tutorials use the second. In the illustrative example every name and number is a placeholder; the Synthetic tutorial data sets every value the synthetic project fixes and labels the rest as illustrative.
8. **Close the general settings.** Press the cross. Close them.
9. **The longer flow.** The full pipeline has 13 steps, from naming the folders to the summary. It adds Simulation, Architecture, Optimisation, Training and Run.

In more detail: The level of detail sets which panels each step shows, how much each explanation says and which text of each tutorial step is shown. The workflows have 8, 4, 13, 4 and 4 steps. The data source switches every value the synthetic project fixes.

## Tour 15: Layouts

The layouts editor: what each step shows and in which order. About 4 minutes.

1. **Start.** Opens the general settings at the whole flow, with every layout at its preset.
2. **Open the layouts.** Press Edit the layouts. The editor covers the screen.
3. **Choose a step.** Click Inference in the list of steps. Each step says whether its layout is the preset or yours.
4. **Add an element.** Click Single electrode on the right, or drag it into the middle. The right column lists what this step can show, each with a preview.
5. **Move it up.** Press the arrow on Single electrode to move it up. You can also drag a card onto another to place it before it.
6. **Remove it.** Press the minus on Single electrode. Removing an element only hides it in this step.
7. **Back to the preset.** Press Back to the preset. The step returns to the layout of your level of detail.
8. **Done.** Press Done. The editor closes.

In more detail: A layout is kept per step of the workflow; an element added by a click goes last; dragging a card onto another places it before it. Changing the level of detail resets every layout to the preset of that level.
