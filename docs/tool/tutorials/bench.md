# The preprocessing workbench

A tutorial for the workbench page. The tutorials open from the last button of the rail, at its foot (the question mark below the pages). This page follows the tours step by step; you can follow it without them.

## Purpose

The workbench prepares one recording for a model, from raw voltage (spike detection first) or from spike trains, up to the smoothed trace and the windows. Its panels show the effect of every setting live on a short part of the recording; its pages hold every option: the recording's metadata and state as SpikeInterface reports them, the settings and the configuration they produce, the compliance with the simulated data, and the arrangement of the panels. Applying to the whole recording is a separate action whose result is saved.

## How the screen is organised

At rest the screen shows a top bar of one row (the layout's name, the workflow, the link to the data-analysis layout, the four layers, Explanations, Pause motion, the palettes), the rail of icons on the left, the panels in the middle and a status bar of one row. A click on a rail icon opens its page beside the rail; a second click, Escape or the close button closes it. A panel's header holds its name, where its data came from, its own options and the expand button.

## The synthetic data

The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes. The synthetic data have no raw voltage, no spike detection, no electrodes and no regions: the recordings shown are illustrative, made in the page from a seed, and are cut with the synthetic bank's values. The bank's smoothing (0.04 s) is the simulator's and is recorded by no bank.

## Tour 1: The workbench at a glance

The panels, a panel's options, expanding a panel, the rail, the status bar. About 4 min, 18 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **The layout.** It prepares one recording for a model, from raw voltage or spike trains to the windows.
3. **Panels in zones.** Eight zones in two rows of four; a panel with empty room below or to its right takes it, downwards first.
4. **A panel.** The panel draws a short part of the recording: the preview span.
5. **Where the data came from.** Computed now and saved, or read back from the saved results.
6. **The panel's own options.** Only what concerns this panel: which electrodes it shows, its numbers.
7. **The popover.** They concern this panel only.
8. **Spikes as dots.** At its time and its voltage; zoomed out, one dot per pixel column.
9. **Close the options.** A second click, or Escape.
10. **Expand a panel.** Every chosen electrode stacked, on the same time window.
11. **Back to the panels.** The arrangement is as it was.
12. **The rail.** Metadata, State, Settings, Compliance, Arrangement: one page at a time, beside the rail.
13. **The workflow.** Four workflows contain a preprocessing step; it decides whether the compliance is checked.
14. **The status bar.** One row; each chip opens its page.
15. **The recording.** One recording at a time.
16. **The span.** Every panel draws this preview span.
17. **The steps.** Each chip opens the State page.
18. **The compliance mark.** It opens the Compliance page.

**In more detail.** The shell is the same in every working layout: a top bar of one row, a rail whose buttons open one page at a time as a side sheet, the panels in eight zones (2 rows of 4, the SpikeInterface GUI's scheme: a zone stretches into empty room below, then to its right), and a status bar of one row. A panel's header holds its name, its provenance mark, its options and its expand button.

## Tour 2: Metadata and state of the recording

The Metadata page, the filter, the State page, closing a page. About 4 min, 17 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **Open Metadata.** Everything the recording object holds, read through SpikeInterface.
3. **A page.** Its title row and its content, which scrolls.
4. **The recording.** Channels, samples, sampling frequency, duration, data type, memory.
5. **The probe.** Contacts, their shape and size, the outline, the channel indices.
6. **Filter the keys.** Only the keys that contain it stay.
7. **Per channel.** The channel ids, their locations and every property the recording holds.
8. **Clear the filter.** Every key again.
9. **Provenance.** Its class, the library's version, its arguments.
10. **Open State.** Which preprocessing steps were done.
11. **The State page.** The object's chain, then the tool's steps.
12. **The object's chain.** With no filter or reference, only the raw recording.
13. **Filtered or not.** The annotation the filter sets.
14. **As a pipeline list.** The form the preprocessing travels in to the cluster.
15. **The tool's steps.** Detection, spike trains, exclusion, regions, binning, smoothing, windows.
16. **The close button.** So does Escape.
17. **Close it from the rail.** A second click closes.

**In more detail.** The Metadata page shows what SpikeInterface 0.106 returns for the recording: get_* and has_* items, the property keys with per-channel values, the annotations, the probe, to_dict(). The State page shows the chain of steps recorded by the preprocessed object and the list of {name, params} steps that PreprocessingPipeline accepts, checked here to reproduce the chained calls.

## Tour 3: Choose the recording and the span

The Settings page: simulated data, folder, recording, kind of source, preview span, saved results. About 4 min, 16 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **Open Settings.** Every setting of the workbench, grouped.
3. **The Settings page.** Source, raw signal, detection, electrodes, trace, window, preview and saving.
4. **The simulated data.** They fix the values the compliance is checked against.
5. **The recordings folder.** The tool lists what it finds and reads on demand.
6. **Pick a recording.** Every panel is computed again on it.
7. **Spike trains.** No detection: the trains are used as given.
8. **Metadata of spike trains.** For spike trains there is no SpikeInterface object.
9. **No SpikeInterface object.** The tool's Recording instead.
10. **Back to Settings.** The source group.
11. **Back to raw.** Spikes are found in it with the detection settings.
12. **The sampling rate.** It turns sample numbers into times.
13. **A longer span.** Every panel now shows 20 s.
14. **Move the span.** The shaded part is the span.
15. **Type the span.** In seconds.
16. **Where results are saved.** One folder per recording, each result with its manifest.

**In more detail.** The Source group names the simulated data and the recordings folder, picks one recording and says whether it is raw voltage or spike trains. The preview span is the part every panel draws; the overview strip is the whole recording.

## Tour 4: Raw recordings: filter and detect

The proposed filter and reference, the detection threshold, what the panel shows. About 3 min, 8 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **Open Settings.** The settings are editable now.
3. **A band-pass.** The raw voltage is redrawn, filtered: a Butterworth of order 2, forward and backward (the library's default order is 5).
4. **A reference.** Each sample minus the median of the electrodes of its probe row.
5. **The threshold.** More peaks are detected.
6. **An upper rate.** They are ruled out of the regions.
7. **What changed.** Computed again on the preview span only.
8. **The steps.** Each opens the State page.

**In more detail.** The band-pass (order 2, forward and backward) and the reference (median or average over each probe row) are proposed: the package detects peaks on the recording as given. The detection uses the extraction's detection block.

## Tour 5: From spikes to the trace and the windows

The raster, counts and smoothed trace, the region, the bin, the smoothing, the window. About 4 min, 19 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **The raster.** One row per electrode of the region.
3. **The raster's options.** Its numbers.
4. **Close them.** Nothing changed.
5. **The smoothed trace.** Spikes per bin per electrode, smoothed.
6. **The trace's options.** What it draws, its numbers.
7. **The counts.** The spikes of the region in each bin.
8. **The smoothed trace.** The counts smoothed by a Gaussian, per electrode.
9. **Close the options.** The panel stays as chosen.
10. **Open Settings.** The Trace group.
11. **Another region.** The raster and the trace follow.
12. **The bin width.** Fewer, wider bins.
13. **The smoothing.** A smoother trace.
14. **The window.** Shorter windows.
15. **Open Arrangement.** To bring the windows panel in.
16. **The preset "Window".** The trace, the windows and the probe.
17. **The windows.** Each shaded in turn; the bins left at the end are not used.
18. **Their numbers.** W, the windows of the region, the bins left.
19. **Close them.** The panel stays.

**In more detail.** Spikes are counted in bins of the whole recording, smoothed by a Gaussian (gaussian_filter1d, mode reflect), clipped at zero and divided by the electrodes of the region; the windows are W consecutive bins from the start.

## Tour 6: The map and the whole well

A statistic on the probe, per electrode or interpolated, smoothing, the colour range, the distribution. About 4 min, 14 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **The map.** One cell per electrode, coloured by its value on the span.
3. **The colour scale.** Light is little, dark is much (or the reverse on black).
4. **The map's options.** The statistic, the mode, the smoothing, the colour range.
5. **Burst rate.** Bursts per minute on each electrode.
6. **Interpolated.** A continuous map of the culture.
7. **Smoothing.** A Gaussian over the map.
8. **A fixed range.** The ends stay while you change settings.
9. **Close the options.** The map keeps them.
10. **The whole well.** One dot per electrode, the quartiles and the median.
11. **The well's options.** Its statistic, the median, the quartiles, the electrodes counted.
12. **Close them.** The panel stays.
13. **Expand the map.** It takes the whole middle.
14. **Back.** The arrangement as it was.

**In more detail.** Seven statistics: spike count, firing rate, CV of the ISIs (those three are the package's Session.statistics), mean ISI and three burst statistics (defined, computed here, not yet in the package). Noise level and peak amplitude are proposed and listed only. The colour is the statistic's ramp; holes are left out of both modes and of the summary.

## Tour 7: The probe: choose and exclude

The probe panel, choosing electrodes, excluding them by hand. About 3 min, 8 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **The probe.** The chosen ones filled, the region shown dotted, those left out marked.
3. **The probe's options.** What a click does, quick choices, the exclusions.
4. **Clicks exclude.** A click now rules an electrode out.
5. **Exclude one.** The regions are formed again without it.
6. **Clear the exclusions.** Every electrode back.
7. **Clicks choose.** Choosing marks electrodes for the expanded stack.
8. **Close the options.** The probe as you left it.

**In more detail.** The probe panel marks the electrodes below the lower firing-rate threshold, above the upper one (proposed) and excluded by hand. Exclusion by hand is passed to the regions as the code's exclude list.

## Tour 8: Compliance with the simulated data

The three states of the Compliance page, the checks and their classes. About 5 min, 23 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **Open Compliance.** The values compared with the simulated data.
3. **The verdict.** With the reasons below, when the explanations are on.
4. **The checks.** Each row: the value here, the bank's, the verdict.
5. **Checked by the code.** The bin width must equal the bank's.
6. **Compared here.** W and the window's length in seconds.
7. **Not recorded.** The smoothing width.
8. **Open Settings.** To change a value.
9. **A wrong bin.** The code would refuse it.
10. **The mark.** Click it for the page.
11. **The workflow list.** Four workflows.
12. **The list.** The current one ticked.
13. **No inference.** No model is applied, so nothing is checked.
14. **Not activated.** One line: not part of this workflow.
15. **Back to the full pipeline.** Inference again.
16. **No simulated data.** Prototype only: this switch stands for what you gave.
17. **The field that fixes it.** Giving them makes the check possible.
18. **Give them.** The one field that fixes it.
19. **Open Arrangement.** To bring the compliance panel in.
20. **Everything.** All eight panels.
21. **The compliance panel.** The same rows as the page.
22. **Its options.** A way to the Compliance page.
23. **Close them.** The panel stays.

**In more detail.** Three states: with no inference in the workflow the check is not activated; with inference but no simulated data and no model file the page and the status bar say that nothing is checked, in the flag colour; with the reference known, the checks of the code (refused), the proposed ones and what the bank does not record.

## Tour 9: Arrange the panels

Presets, assigning a panel to a zone, removing it, your arrangement, the JSON. About 3 min, 11 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **Open Arrangement.** The zones as a small grid and the list of panels.
3. **The page.** Choose a zone, then a panel.
4. **A preset.** The map, the raster, the whole well and the trace.
5. **The zones.** Top row zones 1 to 4, bottom row 5 to 8.
6. **Choose a zone.** Then a panel to put there.
7. **Put the map there.** It moves to zone 3.
8. **The panels.** Not placed panels are not computed.
9. **Remove a panel.** One click.
10. **As JSON.** Zone to panel.
11. **Reset.** The preset Signal.

**In more detail.** The arrangement follows the SpikeInterface GUI: eight zones in two rows of four, described by a small JSON (zone to panel). A zone with free room below stretches into it first, then to its right; rows and columns no panel reaches give their room.

## Tour 10: Waiting, saving and applying

The waiting mark, Recompute, applying to the whole recording, the configuration and its copy. About 3 min, 12 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **The waiting mark.** With what is computed and how far.
3. **The raw panel's options.** Its own options and Recompute.
4. **Recompute.** The waiting mark shows while it works.
5. **Close the options.** The panel is up to date.
6. **Open Settings.** Preview and saving at its end.
7. **Apply to the whole recording.** Every region's windows, with the waiting mark.
8. **The result.** Regions times windows, the windows' shape.
9. **Preview and saving.** The preview is short; Apply is the whole.
10. **The configuration.** The same whether it runs here or on a cluster.
11. **Copy it.** To paste it into the project's file.
12. **Applied.** Its chip opens the State page.

**In more detail.** Every result is saved and read back when its manifest (the values that produced it) matches; the provenance mark says computed now, saved, or read from the saved results with the date. The waits are simulated, seeded and growing with the size of the request.

## Tour 11: Expanded views

The stack of every electrode, choosing some on the probe, the time window, the overlaid traces. About 4 min, 19 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **Expand the raw voltage.** Every electrode stacked.
3. **The expanded view.** Its own controls above it.
4. **Zoom in time.** The window narrows inside the span.
5. **Fit.** Or double click.
6. **Choose some.** The probe appears to choose others.
7. **The probe.** Shift for a rectangle.
8. **Quick choices.** In probe order.
9. **The marks.** Five shapes.
10. **Row height.** From 16 to 80 px.
11. **Where you point.** Its row, column and place.
12. **How many.** Scroll for all.
13. **The stack.** The spikes as dots.
14. **The way back.** So does Escape.
15. **Back.** The arrangement as it was.
16. **Expand the trace.** Larger, with other regions overlaid.
17. **Regions overlaid.** Each region a line.
18. **The large trace.** With the windows' boundaries.
19. **Back.** The arrangement as it was.

**In more detail.** Expanding the raw voltage or the raster shows every chosen electrode stacked, detected only for the rows in view; expanding the trace overlays the regions. The time window is shared by every time panel, expanded or not.

## Tour 12: Layers, the model and explanations

The four layers, a loaded or prepared model, the Explanations switch. About 3 min, 16 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **Standard.** More settings and statistics are listed.
3. **Expert.** The code's keys appear under each setting.
4. **Author.** For someone preparing a model.
5. **Explanations on.** An "i" appears beside each setting.
6. **Open Settings.** Each setting with its i.
7. **Explain a setting.** It appears at the foot of the page.
8. **The explanation.** What it does, what it changes, its typical values.
9. **At the foot of the page.** The page scrolls above it.
10. **An i outside a page.** Its explanation opens in a card above the status bar.
11. **The card above the status bar.** Closed by its button or Escape.
12. **Back to Settings.** The model's mode is in its Source group.
13. **Preparing a model.** The settings become editable here.
14. **A loaded model.** Its values come back.
15. **Explanations off.** Labels, values and units only.
16. **Back to guided.** The fewest settings.

**In more detail.** The layer decides which settings, statistics and pages' items are listed and how much an explanation says. With the explanations off, the layout has no running text.

## Tour 13: Motion, palettes and the way on

Pausing motion, the palettes, the tutorials and the links. About 2 min, 12 steps.

1. **Start.** The Synthetic tutorial data are the synthetic project's simulated cultures: a simulator of 100 neurons draws their spikes from known parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and T_win = 180 s, and no number of electrodes.
2. **The top bar.** Nothing else.
3. **Pause motion.** Nothing moves; the waiting mark is drawn still.
4. **Resume.** The waiting mark turns again.
5. **A palette.** The panels follow.
6. **Back to rose.** The default palette.
7. **Data analysis.** Electrode, culture, spikes and bursts, on the preprocessed recording.
8. **The tutorials.** Each says what it covers.
9. **The list.** With its length.
10. **How preprocessing works.** The same rules, animated, step by step.
11. **The main view.** Where a model is applied.
12. **Close the list.** Back to the panels.

**In more detail.** Pause motion stops every animation. The palettes are the viewer's four, each with two quiet secondary hues, a reserved "in order" colour, the flag colour and three sequential ramps for the maps. The tutorials list holds the links to the explainer and the main view.
