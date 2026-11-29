# Preprocessing: from a recording to the windows the model reads

A tutorial for the Preprocess page. It follows the page's tours step by step; you can follow it without them.

## Purpose

The page shows how a recording becomes the windows the model reads, in eight stages: raw voltage, detected spikes, electrodes kept, regions, binning, smoothing, the pooled trace and the window. The signal is synthetic and made in the page (illustrative); the rules applied to it are the code's, so every value changes the drawing as it would change the windows. The values come with a model and are read-only; they are set only while a model is prepared, in the author layer.

## The synthetic data

The Synthetic tutorial data are the synthetic project: cultures made by a simulator, so the true parameters behind every window are known (the simulator drew them and recorded them). They are made by a simulator of 100 neurons whose spikes are pooled together; the pooled trace has one sample every 0.01 s (100 Hz) and is smoothed with a 0.04 s kernel, divided by the 100 neurons, and cut into windows of 180 s (W = 18000 bins), back to back from the start.

The page works on one recording at a time, chosen among those found in a folder (an illustrative folder of six, each with its own signal); choosing another redraws the whole chain on it. With the synthetic source the folder is the synthetic cohort's, whose windows are already traces made by the simulator.

What the synthetic data do not have: raw voltage, spike detection, electrodes, a grid, a firing-rate threshold and regions. For those stages the page shows its own illustrative signal with the extractor's default values, and says so. In the page, the data source "Synthetic tutorial data" sets the bin width, the smoothing and W to the synthetic values; the drawn recording is then 400 s long so that two windows fit.

## Tour 1: The chain, stage by stage

The eight stages from a recording to a window, on the synthetic data. About 5 min, 13 steps.

1. **Start on the Synthetic tutorial data.** The Synthetic tutorial data are the synthetic project: cultures made by a simulator, so the true parameters behind every window are known (the simulator drew them and recorded them). The tour selects them, the guided layer and an existing model.
2. **The folder of recordings.** The tool lists what it finds in the folder and reads one recording at a time; it never loads them all.
3. **Choose a recording.** Each recording has its own signal (illustrative): its own rates and active electrodes. Choosing one redraws every stage on it.
4. **Stage 1: Raw voltage.** Raw voltage only exists for a recording read as voltage; a recording read as spike trains skips this step. The synthetic data have no counterpart for this stage, so the page draws its own illustrative signal here. The synthetic data are spike times of 100 simulated neurons, with no voltage and no electrodes.
5. **Stage 2: Detected spikes.** Filled marks are detected spikes; rings are planted spikes the rule misses. The exclusion sweep (the band) keeps one spike per dip. The synthetic data have no counterpart for this stage, so the page draws its own illustrative signal here.
6. **Stage 3: Electrodes kept.** An electrode is kept when its mean firing rate is at least the threshold (0.1 Hz here). The synthetic data have no counterpart for this stage, so the page draws its own illustrative signal here. The synthetic data have no electrodes and no threshold: all 100 neurons are pooled.
7. **Stage 4: Regions.** The most active free electrode becomes a centre and takes its nearest free neighbours, until there are enough regions. The synthetic data have no counterpart for this stage, so the page draws its own illustrative signal here. The synthetic data have no grid and no partition.
8. **Stage 5: Binning.** The bin width is 0.01 s in the synthetic data: one bin per sample of their 100 Hz trace. The drawn spikes are the page's illustrative ones.
9. **Stage 6: Smoothing.** The kernel's width is 0.04 s in the synthetic data, 4 bins of 0.01 s; the smoothing is the same function as for recordings.
10. **Stage 7: Pooled trace.** The trace is in spikes per bin per electrode. The synthetic data divide by the 100 neurons instead: spikes per bin per neuron, the same kind of average.
11. **Stage 8: The window.** W = 18000 bins in the synthetic data (180 s at 100 Hz); the drawn recording is 400 s, so two windows fit and the rest is not used.
12. **Previous and next.** Previous and Next move one stage; Overview shows all eight.
13. **What the inspector says.** It lists the values the stage reads, each with its explanation.

**In more detail.** Stages 1 to 4 (voltage, detection, electrodes kept, regions) have no synthetic counterpart: the synthetic simulator writes spike times for 100 neurons that are pooled together, so the page draws its illustrative signal there. Stages 5 to 8 use the synthetic values: Delta t = 1 / fs = 0.01 s, sigma_sm = 0.04 s, the pooled trace divided by the number of units, and W = round(T_win fs) = 18000. The recordings of the folder are illustrative: six, each made from its own seed.

## Tour 2: Run through

The whole chain animated. About 1 min, 4 steps.

1. **Start on the Synthetic tutorial data.** The Synthetic tutorial data are the synthetic project: cultures made by a simulator, so the true parameters behind every window are known (the simulator drew them and recorded them).
2. **Run through.** Each stage is shown for a few seconds with its animation.
3. **Watch the stages.** The same eight stages as the first tour, one after another.
4. **Back to the overview.** Overview stops the run and shows all stages.

**In more detail.** The run-through moves the camera from stage 1 to stage 8, about 2.6 s each, then returns to the overview. The drawing loop stops when the page is hidden or closed.

## Tour 3: The settings, group by group

Every group of the left panel. About 3 min, 7 steps.

1. **Start in the standard layer.** Values are visible and read-only in this layer.
2. **Spike detection.** The detection values: method, peak sign, threshold, sweep and the sampling rate. The synthetic data have none of them: no voltage, no detection. The tour opens the threshold's explanation. Method and sign each have one value the code accepts.
3. **Electrodes kept.** The firing-rate threshold. The synthetic data have no counterpart. The tour opens its explanation.
4. **Regions and the grid.** How many regions, how many electrodes each, and the grid. The synthetic data have none: one pool of 100 neurons. The tour opens the number of regions.
5. **Bins and smoothing.** The bin width and the smoothing: 0.01 s and 0.04 s in the synthetic data. The tour opens the bin width.
6. **The window.** W, the window's length: 18000 bins in the synthetic data. It is the model's, never editable. The tour opens W.
7. **The explanation card.** It adds what it works with, what it changes and typical values.

**In more detail.** The groups follow the stages: detection (stages 1-2), electrodes kept (3), regions and the grid (4), bins and smoothing (5-6), the window (8). Only bins, smoothing and W have synthetic values; the rest shows the extractor's defaults.

## Tour 4: An explanation card

How one value is explained at each layer. About 2 min, 7 steps.

1. **Start in the standard layer.** Values are read-only here.
2. **Open the bin width.** The i opens the card in the inspector.
3. **Read the card.** It says what it works with, what it changes and typical values.
4. **Switch to expert.** The card gains the formula, the range and the code location.
5. **The formula and the code.** It names where the code reads the value.
6. **Switch to author.** The card gains the bundle and what must match.
7. **The bundle and what must match.** And what has to agree with it.

**In more detail.** Each value has one text with four levels; the inspector shows the level of the current layer. The texts are shared by every page of the tool.

## Tour 5: The four layers

Guided, standard, expert and author. About 3 min, 9 steps.

1. **Guided.** Guided shows the chain and plain captions.
2. **The stage list.** Each has a one-line caption.
3. **Standard.** Values become visible, read-only, with what each changes.
4. **Values, read-only.** The note says why: they came with the model.
5. **Expert.** Each value shows its key and the code's range.
6. **Open the regions.** The inspector shows its formulas.
7. **Formulas, code, refusals.** They are the code's rules.
8. **Author.** The configuration block appears.
9. **The configuration block.** It is read-only with an existing model.

**In more detail.** A layer changes which controls are shown and how much detail each explanation has; every layer has explanations. Formulas, code locations and refusals start in the expert layer; the configuration block in the author layer.

## Tour 6: Existing model or preparing one

The read-only rule. About 3 min, 8 steps.

1. **An existing model.** With an existing model nothing is editable, in any layer.
2. **Read-only.** The model was trained on data cut with it.
3. **Preparing a model.** Now the author layer edits.
4. **Change the bin width.** The drawing follows at once.
5. **The same value on another recording.** The values are one set for all recordings and the simulated data, not one per recording.
6. **The block follows.** It is what the model would carry.
7. **Back to the existing model.** The model's values come back.
8. **W is never editable.** It is the model's length, not an extraction value.

**In more detail.** The preprocessing values are set once, while a model is prepared, in one block shared by the simulated data and the recordings; afterwards they are read-only. The export checks the bin width against the simulated bank's.

## Tour 7: The configuration block and its problems

The block and a sweep too short. About 3 min, 7 steps.

1. **Start as an author.** With an existing model.
2. **Prepare a model.** The values become editable.
3. **The block.** It says whether the code would accept it.
4. **A sweep too short.** The control shows a problem.
5. **The problem on the card.** It names the smallest sweep that works: 0.099 ms here.
6. **Fix the sweep.** The problem goes away.
7. **See the spikes again.** Spikes are found again.

**In more detail.** The sweep in samples is int(exclude_sweep_ms fs_raw / 1000); SpikeInterface detects nothing when it is 0, which the code's validation does not catch. The card flags it with the smallest working sweep at the current rate.

## Tour 8: W, the window's length

The model's window and the tensor. About 2 min, 7 steps.

1. **Start in the standard layer.** On the Synthetic tutorial data.
2. **Open W.** Its card opens.
3. **What W is.** Synthetic windows: 180 s at 100 Hz.
4. **The window stage.** Two windows fit in the 400-s drawn recording.
5. **What the encoder receives.** (n, 1, 18000): n windows, one channel.
6. **The illustrative signal.** W becomes 256 bins there.
7. **Back to the synthetic data.** W is 18000 again.

**In more detail.** W is the bundle's window length, round(T_win fs) for the synthetic data (18000); the windows start at j W and the encoder reads (n, W) as (n, 1, W).

## Tour 9: The live numbers

The numbers at the bottom. About 2 min, 5 steps.

1. **Start.** On the Synthetic tutorial data.
2. **Five numbers.** Each is computed from the values.
3. **Open the kernel width.** Its value opens in the inspector.
4. **The smoothing.** It is 0.04 s in the synthetic data.
5. **See the kernel.** The kernel slides over the counts.

**In more detail.** The numbers are recomputed on every change: W, sigma_b = sigma_sm / Delta t and its radius, the kept electrodes of the patch, the regions or the refusal, and the input shape (n, 1, W).

## Tour 10: Data, palettes, motion and the way on

The data source, the palettes, pausing motion, the tutorials and the links. About 2 min, 10 steps.

1. **The illustrative signal.** Its values are the extractor's defaults.
2. **The Synthetic tutorial data.** The Synthetic tutorial data are the synthetic project: cultures made by a simulator, so the true parameters behind every window are known (the simulator drew them and recorded them).
3. **Another palette.** The page and the drawing change colour.
4. **Back to rose.** The default palette.
5. **Pause motion.** The drawing stays still and Run through is off.
6. **Run through is off.** Nothing moves: no drawing, no run-through, no transitions.
7. **Resume motion.** The animations start again.
8. **Open the workbench.** The workbench is minimal: live views of a short part of one recording.
9. **The tutorials.** Each says what it covers and how long it takes.
10. **The model builder.** It shows the networks the windows go into.

**In more detail.** The data source sets the values a model would carry: the illustrative signal with the extractor's defaults, or the synthetic project's bin width, smoothing and W. The palettes change only the colours. Pause motion stops every animation; the workbench applies the same rules to one recording at a time without the animation.
