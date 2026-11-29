# The preprocessing workbench

A tutorial for the workbench page. It follows the page's tours step by step; you can follow it without them.

## Purpose

The workbench prepares the recordings for a model, from raw voltage (spike detection first) or from spike trains, up to the smoothed trace and the windows. It shows the effect of every setting live on a short part of one recording, checks the values against the simulated data the model is trained on, writes the configuration, and applies it to the whole recording, saving the result.

## The synthetic data

The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes. The synthetic data have no raw voltage, no spike detection, no electrodes and no regions: the recordings shown are illustrative, made in the page from a seed, and are cut with the synthetic bank's values. The bank's smoothing (0.04 s) is the simulator's and is recorded by no bank.

## Tour 1: The workbench at a glance

The three panels, the live views and the strip at the bottom. About 3 min, 12 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **The live views.** The views share one time axis and are redrawn whenever a value changes.
3. **Spikes as dots.** Zoomed out, one dot per pixel column.
4. **Zoom with the wheel.** All the views share one time window.
5. **Fit.** The window is shown beside the buttons.
6. **The source panel.** The simulated data, the folder, the recording, the kind of source, the span.
7. **The settings panel.** Raw signal, detection, electrodes, regions, bin width, smoothing, window.
8. **The strip at the bottom.** Checks made by the code apart from checks proposed here.
9. **Hide the source panel.** The views take the room.
10. **Show it again.** It comes back as it was.
11. **Hide the settings.** The views widen.
12. **Show the settings.** Back to the three panels.

**In more detail.** The centre draws four views of the preview span on one time axis. With a raw recording the raw voltage is on top; with spike trains it is absent. The left and right panels hide with the handles on their edges.

## Tour 2: Choose the recording and the span

The simulated data, the folder, one recording, the kind of source, the preview span. About 3 min, 9 steps.

1. **The simulated data.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **The recordings folder.** The recordings are not loaded: one is read when you open it.
3. **Pick a recording.** Its views are computed again on its own signal.
4. **Spike trains.** The raw view and the detection settings disappear.
5. **Back to raw.** The raw voltage view returns on top.
6. **The sampling rate.** It turns sample numbers into times.
7. **A longer span.** All the views now show 20 s.
8. **Move the span.** The shaded part is the span shown.
9. **Where results are saved.** One sub-folder per recording, each result with its manifest.

**In more detail.** The left panel names the simulated bank, the recordings folder and one recording, the kind of source and the preview span. The span is chosen on a strip of the whole recording; the preview never changes how the whole recording is cut.

## Tour 3: Expand a view and choose electrodes

A view on the whole layout, every electrode stacked, the probe to choose some, returning. About 4 min, 19 steps.

1. **Start.** A raw recording, the four views.
2. **The Expand button.** A drag on a view moves in time instead.
3. **Expand the raw voltage.** The side panels and the bottom strip give way.
4. **The whole page.** The panels and the strip at the bottom are out of the way.
5. **How many rows.** At most 41 rows are drawn at once.
6. **Every electrode, stacked.** Each row has its threshold line and its peaks.
7. **Scroll down.** The rows below are detected as they come into view.
8. **Which electrode.** Row and column, and the position in micrometres.
9. **Taller rows.** Fewer rows per screen, more detail per row.
10. **Some electrodes.** The probe is only for choosing electrodes.
11. **A rectangle on the probe.** Click toggles one electrode; Shift and click chooses a rectangle from the last one.
12. **This region.** Exactly the region's electrodes are chosen.
13. **Invert.** Every electrode but the region's.
14. **The marks.** Shape and colour, as in the data inspector.
15. **Zoom in time.** Shift and wheel, or a drag, moves in time; a double click fits.
16. **The settings drawer.** The settings stay at hand while expanded.
17. **Settings while expanded.** Change one and watch the stack follow.
18. **The way back.** The page returns as it was before.
19. **Back to all views.** The page returns as it was.

**In more detail.** An expanded view takes the whole page; the side panels and the bottom strip give way and the settings stay in a drawer. The raw voltage shows every electrode stacked (All) or those chosen on the probe (Some); only the rows in view, at most 41, are drawn and detected.

## Tour 4: Expanded traces and a longer span

The expanded trace with regions overlaid, the larger preview span. About 3 min, 7 steps.

1. **Start with spike trains.** Spike trains are cheap to process: spans up to 300 s.
2. **A minute of recording.** All the views now show a minute.
3. **Type the span.** Or click the strip above.
4. **Expand the trace.** It takes the whole page.
5. **Overlay another region.** Two traces on one axis.
6. **The large trace.** The first region in the accent colour.
7. **Back.** Escape does the same.

**In more detail.** The preview span goes to 300 s for spike trains and to 30 s for raw voltage (from the measured cost of the detection, about 1 ms per electrode-second), with direct entry of its start and length. The expanded counts and trace overlay several regions and show the windows' boundaries.

## Tour 5: Raw recordings: filter and detect

The raw voltage, the proposed filter and reference, the spike detection. About 4 min, 8 steps.

1. **Prepare a model.** Now the values can be set.
2. **The raw voltage.** The dashed line is the threshold; the dots are spikes found.
3. **Other electrodes.** The raw view shows three at a time.
4. **The detection settings.** The method and the sign are fixed by the code.
5. **Lower the threshold.** More peaks are detected; watch the views update.
6. **Filter and reference: proposed.** They act before the detection.
7. **Turn the band-pass on.** The noise and the peaks change.
8. **A median reference.** The common signal of the region is removed.

**In more detail.** The raw view shows the processed voltage of three electrodes of the region with the threshold line -T sigma and the peaks detected by the SpikeInterface by_channel rule. The filter and the reference are proposed settings; the detection settings are the extraction's.

## Tour 6: From spikes to the smoothed trace

The raster, the counts, the smoothed trace and the windows, the regions. About 4 min, 10 steps.

1. **Prepare a model.** On the Synthetic tutorial data.
2. **The spikes.** From the detection, or the spike trains as given.
3. **The regions.** Each region pools its electrodes into one trace.
4. **Another region.** All the views follow.
5. **The counts per bin.** One bar per bin.
6. **A wider smoothing.** The trace becomes smoother.
7. **The trace and the windows.** A window is W bins; here 180 s.
8. **Electrodes kept.** An upper limit is proposed too.
9. **An upper threshold.** The most active electrodes leave the regions.
10. **Turn it off.** The regions return.

**In more detail.** The raster, the counts and the smoothed trace are computed with the code's rules on the preview span; the values on the span equal those of the whole trace. The windows start at multiples of W bins from the start.

## Tour 7: Compliance with the simulated data

The checks the code makes, the checks proposed here, what cannot be compared. About 3 min, 8 steps.

1. **Prepare a model.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **Checked by the code.** The synthetic bank records no electrodes per region.
3. **A different bin width.** The status turns to a refusal.
4. **Back to the bank's.** The refusal goes away.
5. **Checked here, proposed.** W in bins and the window's seconds.
6. **Another window length.** The proposed check fails; the code's does not.
7. **The bank's window.** Everything complies again.
8. **Not comparable.** The bank does not record it.

**In more detail.** Two classes: what sbitool/export.py _extraction_vs_bank compares (the bin width with the sidecar's w_size, the electrodes per region with latent_spec.n_e when present), and what is checked here and proposed (W and W times the bin width against the bank's W and T_win). The smoothing is recorded by no bank.

## Tour 8: Waiting, saving and applying

The waiting mark, where each view comes from, Recompute, the configuration, Apply. About 3 min, 8 steps.

1. **Start.** Each view says where its data came from.
2. **Recompute.** The waiting mark turns while it computes.
3. **Where the data came from.** Just recomputed: computed now, and saved.
4. **A recording processed before.** Its views are read back without a wait.
5. **The configuration.** The block a model is written with.
6. **Its content.** Proposed settings sit under their own key.
7. **Apply to the whole recording.** It reads the saved result or computes it.
8. **The saved result.** Regions times windows: the model's input.

**In more detail.** Every result is saved and read back when its values match (proposed layout: sbitool_cache/<recording>/ with a manifest). While something computes, its view shows the waiting mark and the progress; a newer request replaces an older one.

## Tour 9: Layers, modes and explanations

The four layers, the two modes, the Explanations switch. About 3 min, 10 steps.

1. **Start.** Four layers: guided, standard, expert, author.
2. **The standard layer.** The detection method and sign appear.
3. **Explanations on.** An i appears beside each value.
4. **Explain the bin width.** It opens at the top of the right panel.
5. **The explanation.** More in higher layers.
6. **The expert layer.** Formulas appear under the views.
7. **Preparing a model.** Still read-only below the author layer.
8. **The author layer.** Now the settings have controls.
9. **A loaded model.** Everything is read-only again.
10. **Explanations off.** Back to labels and values.

**In more detail.** Layers change the detail; the two modes decide whether anything can be edited: with a loaded model nothing is, in any layer; while preparing, only the author layer edits. The Explanations switch is off by default.

## Tour 10: Motion, palettes and the way on

Pausing motion, the palettes, the tutorials and the links. About 2 min, 8 steps.

1. **Pause motion.** The waiting mark stands still.
2. **Resume motion.** The waiting mark turns again.
3. **Another palette.** The page and the views change colour.
4. **Back to rose.** The default palette.
5. **The tutorials.** Each says what it covers.
6. **How this works.** The same rules, animated, step by step.
7. **The data inspector.** Statistics of the recordings.
8. **The main view.** Where a model is applied.

**In more detail.** Pause motion stops every animation: the waiting mark is drawn still and no transition runs. The palettes are the viewer's four. The links lead to the explainer, the data inspector and the main view.
