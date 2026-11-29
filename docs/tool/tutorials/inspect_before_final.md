# The data inspector: tutorial

The data inspector is a working screen for looking at each recording of a folder before a model uses it: the probe with a statistic for each electrode, the voltage and the spikes of the electrodes you select, the electrodes you leave out, the thresholds, and whether the regions the model needs can still be formed. This page follows the interactive tours (the Tutorials button) step for step, so it can be read without them.

## The data the tutorials run on

Synthetic tutorial data: the synthetic project, whose true parameters are known because its windows are simulated. It has no electrodes, no probe and no spike detection (each window pools 100 simulated neurons), so these tours run on the illustrative recordings of this page, made from a fixed seed and labelled as such.

The synthetic project (the "Synthetic tutorial data" source) is a test with known answers: its windows are simulated by the bench burst generator from parameters drawn at random, at 100 Hz, 180 s per window, each window the smoothed spike count of 100 simulated neurons divided by 100. Because it has no electrodes, no probe and no spike detection, nothing on this screen applies to it; the tours choose it at their start, say so, and work on the six illustrative recordings of the page (three of raw voltage, three of spike trains), which are made from fixed seeds. The rules applied to them are the code's.

## Tour 1: A first look at a recording

Open a recording, read its probe, see one electrode. About 4 minutes.

1. **Start from the tutorial data.** Choose "Synthetic tutorial data". The synthetic project simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The tours therefore use the page's illustrative recordings.
2. **The panel of the data.** The left panel holds the source, the folder and its recordings, the span of the statistics, the saved results and the probe's facts.
3. **The folder.** The folder is named, not loaded: the tool lists its recordings and reads one on demand. The path and the list here are illustrative.
4. **Open a raw recording.** Open culture_03.h5 (raw voltage). Its spikes are detected electrode by electrode while the waiting mark runs; the controls stay usable.
5. **Read the probe.** The electrodes are drawn on their grid, one cell per pitch of 60 um. The colour is the firing rate over the span.
6. **The colour scale.** The scale runs from the smallest to the largest value among the electrodes that have one, in the statistic's unit.
7. **The marks.** Each mark has a shape, not only a colour: dashed ring below the lower threshold, triangle above the upper one, cross excluded by hand, square selected; the counts follow.
8. **Select one electrode.** Click one electrode; it is outlined by a square.
9. **Its voltage and its spikes.** The selected electrode's voltage is read for the view shown (2 s by default) and drawn with its spikes as ticks.
10. **Spikes only.** Traces, Spikes or Both: the view of the selected rows.
11. **The panel of numbers.** The right panel holds the table of the selected electrodes, the exclusions and what enters the regions.
12. **What enters the regions.** Kept of all, and whether the regions can be formed: 9 regions of 9 electrodes need 81 valid electrodes, and the partition can need more.

**In more detail.** The detection is the code's route for raw voltage, sbitool/recordings/si.py from_recording: SpikeInterface detect_peaks with method by_channel, peak sign negative, threshold 5 times the noise level, an exclusion sweep of 1 ms, the noise level estimated per channel as the median absolute deviation divided by 0.6744897501960817 on 20 random chunks of 500 ms drawn with seed 0. In this page the detection runs on an illustrative signal and gives the same spikes as SpikeInterface on that signal. The probe's colour is the rate n / (t1 - t0) over the span; the marks use the whole recording's rate N_e / T_rec.

## Tour 2: Selecting electrodes and viewing them

Click, add, rectangle, all, none, invert, keyboard; zoom and scroll. About 4 minutes.

1. **Start from the tutorial data.** Choose "Synthetic tutorial data". The synthetic project simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The tours therefore use the page's illustrative recordings.
2. **Open culture_04.h5.** Open culture_04.h5 (raw voltage); its spikes are detected first.
3. **Drag a rectangle.** Drag a rectangle on the probe to select the electrodes inside it.
4. **Add one more.** Shift-, ctrl- or cmd-click adds an electrode, or removes it if it was selected.
5. **Invert.** "Invert" swaps selected and not selected.
6. **All.** "All" selects every electrode of the recording.
7. **None.** "None" clears it; Escape on the probe does the same.
8. **From the keyboard.** With the probe focused, the arrow keys move a dotted focus, space selects or deselects it, Escape selects none, ctrl or cmd and A all.
9. **Zoom the probe.** The wheel over the probe zooms it around the pointer; when zoomed, drag pans it (shift-drag still draws a selection rectangle).
10. **Fit the probe.** "Fit" (or a double-click on the probe, or 0 with the probe focused) returns to the whole probe; + and - zoom by 2.
11. **Zoom in on the time.** "+" halves the window, "-" doubles it, "Fit" shows the whole span; the window and the zoom are written beside them.
12. **Zoom with the wheel.** One notch of the wheel zooms by 1.25 around the pointer; a trackpad zooms smoothly in proportion. Shift and the wheel, or a sideways swipe, pans in time.
13. **Drag to pan.** Dragging the traces pans the view; the voltage of the new window is read under the small waiting mark while the old one stays drawn.
14. **Pan with the arrows.** The arrows move the view by half its length; with the view focused the left and right keys move it by a quarter.
15. **Voltage only.** "Traces" draws the voltage alone; at most 16 rows are drawn, the lowest ids first.
16. **Spikes as dots on the trace.** "Both" draws each detected spike as a dot on the voltage, at the spike's sample and the voltage there.
17. **Several spikes in one dot.** Pointing at a dot shows "n spikes" when it stands for several in one pixel column, or the spike's time.
18. **Fit.** "Fit", a double-click on the traces or 0 shows the whole span; past 4 s the voltage is not drawn and the spikes become ticks.
19. **The selected electrodes' numbers.** One row per selected electrode: count, rate, CV, noise and peak amplitude over the span.

**In more detail.** The time view is kept as a zoom level and a start: the zoom on a grid of 1e-9 and the start on a grid of 1 microsecond, so that zooming in and out again returns to exactly the same window; the window is never shorter than 5 ms and never leaves the span. The wheel zooms by 1.25 per notch around the pointer (trackpad deltas in proportion), shift and the wheel pans; the probe zooms from 1 to 8 times. Selection is a sorted set of electrode ids. A drag of more than 4 px is a rectangle that selects the electrodes whose centres lie inside it (added to the selection with shift, ctrl or cmd). The trace view stays inside the span; its length runs from 0.05 s to the span's length; the voltage is read only for views of 4 s or less and drawn as its minimum and maximum per pixel column, at most 16 rows.

## Tour 3: The statistics of each electrode

Count, rate, CV, noise, peak amplitude, burst; the span. About 4 minutes.

1. **Start from the tutorial data.** Choose "Synthetic tutorial data". The synthetic project simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The tours therefore use the page's illustrative recordings.
2. **Open a spike-train recording.** A spike-train source is used as it is: no detection, no voltage.
3. **Spike count.** Count: n_e, the spikes with t0 <= t < t1.
4. **Regularity (CV).** CV of the inter-spike intervals: their spread over their mean, defined from 4 spikes.
5. **Open a raw recording.** Noise and amplitude exist only for raw voltage; open culture_01.h5.
6. **Noise level.** Noise: the MAD noise level of the whole recording, which the detection threshold multiplies.
7. **Peak amplitude.** Peak amplitude: the median voltage at the electrode's detected peaks in the span; negative.
8. **Burst statistic.** Its definition has not been chosen: no number and no formula are shown.
9. **Choose a span.** The statistics follow the span [t0, t1); a new span is computed under the waiting mark and saved.
10. **Where the numbers came from.** "computed now" just after a computation, "read from the saved results" with the date when they were saved before.
11. **Back to the whole recording.** A span computed before is read from the saved results at once.

**In more detail.** Count, rate and CV are built in the code (Session.statistics: n, n / (t1 - t0), scipy.stats.variation of the intervals for at least 4 spikes). The noise level and the peak amplitude are proposed: the detector computes them and si.from_recording discards them today. The burst statistic is not defined yet. Saved results are proposed: a folder sbitool_cache/ in the recordings' folder, one sub-folder per recording, each result with a manifest of the parameters, the source file's size and modification time and the package version.

## Tour 4: Leaving electrodes out

Exclude, include, and when the regions are refused. About 3 minutes.

1. **Start from the tutorial data.** Choose "Synthetic tutorial data". The synthetic project simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The tours therefore use the page's illustrative recordings.
2. **Open culture_02_spikes.** Open culture_02_spikes (spike trains).
3. **Exclude four electrodes.** "Exclude selected" leaves the selected electrodes out of the regions.
4. **They are crossed out.** The cross marks exclusion by hand; the regions are formed again from the rest.
5. **Put one back.** Each excluded electrode is listed; clicking it includes it again, as does "Include selected".
6. **Too many left out.** With too few valid electrodes the partition is refused; the panel says which region failed and how many were needed.
7. **Include them all again.** Including every electrode restores the regions.

**In more detail.** An excluded electrode is removed before the partition (windows.subregions, exclude), exactly as an electrode below the threshold. The partition ranks the valid electrodes by rate and grows each region from the fastest free electrode with its nearest free valid neighbours; it is refused with InsufficientElectrodesError when a region cannot be completed or fewer than n_subsets regions form.

## Tour 5: The two thresholds

The lower threshold, the proposed upper one, the histogram, model or preparation. About 4 minutes.

1. **Start in the expert layer.** Choose "Synthetic tutorial data". The synthetic project simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The tours therefore use the page's illustrative recordings.
2. **Open culture_02_spikes.** Open culture_02_spikes.
3. **Read-only with a loaded model.** A loaded model fixes the lower threshold (0.1 Hz here) and has no upper one.
4. **Prepare a model.** While preparing a model the thresholds become yours to set (expert and author layers).
5. **Raise the lower threshold.** Electrodes below the lower threshold are left out, like excluded ones.
6. **The histogram.** The histogram of the electrodes' mean rates over the whole recording, with the lower threshold solid and the upper dashed.
7. **Turn on the upper threshold.** The upper threshold (proposed) leaves out electrodes firing faster than it.
8. **Count the marks.** Each kind of electrode left out has its own mark and count.
9. **The author layer.** The author layer adds what belongs to the project's configuration.
10. **One configuration.** Exclusions and thresholds belong to the one configuration and must hold for the simulated data too.
11. **Back to the loaded model.** With a loaded model your changes to the thresholds no longer apply.

**In more detail.** The lower threshold is the extraction key mfr_threshold_hz. The upper threshold is proposed and not in the code: an electrode above it would be passed to the partition as excluded, and the simulated data would need the same rule. With a loaded model both are the model's and read-only; while preparing a model they are set in the expert and author layers.

## Tour 6: Working with the screen

Explanations, layers, panels, saved results, pausing, palettes, links. About 4 minutes.

1. **Start from the tutorial data.** Choose "Synthetic tutorial data". The synthetic project simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The tours therefore use the page's illustrative recordings.
2. **Open culture_03.h5.** Open culture_03.h5.
3. **Turn the explanations on.** With explanations off the screen shows only labels, values and units; on, each setting has its explanation.
4. **An explanation.** The selected setting's explanation at the current level of detail.
5. **More detail.** A layer changes which controls are shown and how much each explanation says.
6. **Turn them off.** Off: no running text, only labels, values and units.
7. **Hide the left panel.** Each side panel can be hidden; the centre takes the room.
8. **Show it again.** The handle on the edge shows the panel again.
9. **Hide the right panel.** Hide the right panel.
10. **And show it again.** Show it again from its handle.
11. **Open another recording.** Open culture_02_spikes.
12. **Come back: no wait.** A recording seen before is read from the saved results, with no wait; the panel gives the date.
13. **Recompute.** "Recompute" ignores the saved result and computes again under the waiting mark.
14. **Pause motion.** Pause stops every animation, the waiting mark included (it is drawn still).
15. **Resume.** Resume motion.
16. **Palettes.** Four palettes, two light and two dark.
17. **The other screens.** The workbench sets the preprocessing on one recording; "How preprocessing works" explains it; the viewer goes on to the posterior.
18. **The probe's facts.** Grid width 48 electrodes per row (12 x 12 drawn) and a pitch of 60 um.
19. **More tutorials.** Every tour is also written out on the tutorial page.

**In more detail.** With explanations off the screen shows only labels, values and units. Every computation that takes time shows the waiting mark with its progress; the wait is simulated with a seeded delay that grows with the size of the request. A newer request on a view replaces the older one, whose result never lands. Pausing motion stops every animation; the computations continue.
